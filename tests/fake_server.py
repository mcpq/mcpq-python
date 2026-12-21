"""In-memory stand-in for the MCPQ plugin (protocol v2), for fast tests without a Minecraft server.

It answers like plugin 2.3 does for the parts the client relies on and records every request
(method name and request as a dict) in ``FakeMinecraft.log``.
"""

from __future__ import annotations

import inspect
import queue
import uuid
from concurrent import futures
from dataclasses import dataclass, field
from typing import Any

import grpc
from google.protobuf.json_format import MessageToDict

from mcpq._proto import minecraft_pb2 as pb
from mcpq._proto import minecraft_pb2_grpc as pb_grpc

OK = pb.Status(code=pb.OK)

WORLDS = [
    ("world", "minecraft:overworld"),
    ("world_nether", "minecraft:the_nether"),
    ("world_the_end", "minecraft:the_end"),
]
MATERIALS = [
    "minecraft:" + name
    for name in (
        "air stone oak_stairs diamond_sword blue_bed red_bed oak_sign oak_wall_sign "
        "spruce_hanging_sign spruce_wall_hanging_sign iron_helmet leather_helmet"
    ).split()
]
ENTITY_TYPES = {"minecraft:pig": True, "minecraft:sheep": True, "minecraft:player": False}


def _status(code: int, extra: str = "") -> pb.Status:
    return pb.Status(code=code, extra=extra)


@dataclass
class FakeEntity:
    id: str
    type: str
    world: str
    pos: tuple[float, float, float]
    yaw: float = 0.0
    pitch: float = 0.0


@dataclass
class FakePlayer:
    name: str
    world: str = "world"
    pos: tuple[float, float, float] = (0.5, 64.0, 0.5)
    yaw: float = 0.0
    pitch: float = 0.0


@dataclass
class FakeMinecraft(pb_grpc.MinecraftServicer):
    mc_version: str = "26.4.1"
    mcpq_version: str = "2.3"
    server_version: str = "26.4.1-81-28342c2 (MC: 26.4.1)"
    log: list[tuple[str, dict[str, Any]]] = field(default_factory=list)
    pvp: dict[str, bool] = field(default_factory=lambda: {name: True for name, _ in WORLDS})
    blocks: dict[tuple[str, int, int, int], tuple[str, str]] = field(default_factory=dict)
    players: dict[str, FakePlayer] = field(default_factory=dict)
    entities: dict[str, FakeEntity] = field(default_factory=dict)
    #: output of runCommandBlocking per command, default ""
    command_output: dict[str, str] = field(default_factory=dict)
    #: material keys the server knows (extend in a test if needed)
    materials: list[str] = field(default_factory=lambda: list(MATERIALS))
    events: dict[int, queue.Queue[pb.Event | None]] = field(default_factory=dict)

    def _record(self, method: str, request: Any) -> None:
        self.log.append((method, MessageToDict(request, preserving_proto_field_name=True)))

    def requests(self, method: str | None = None) -> list[tuple[str, dict[str, Any]]]:
        """The recorded requests, optionally only those of one method."""
        return [entry for entry in self.log if method is None or entry[0] == method]

    def commands(self) -> list[str]:
        """The command strings of all recorded command requests, in order."""
        return [r.get("command", "") for m, r in self.log if m.startswith("runCommand")]

    @staticmethod
    def _world_name(world: pb.World, has_world: bool) -> str | None:
        name = world.name if has_world else WORLDS[0][0]
        return name if name in dict(WORLDS) else None

    # --- server info ------------------------------------------------------------------------

    def getServerInfo(self, request, context):
        self._record("getServerInfo", request)
        return pb.ServerInfoResponse(
            status=OK,
            mcVersion=self.mc_version,
            mcpqVersion=self.mcpq_version,
            serverVersion=self.server_version,
        )

    def getMaterials(self, request, context):
        self._record("getMaterials", request)
        return pb.MaterialResponse(
            status=OK,
            materials=[
                pb.MaterialResponse.Material(
                    key=key,
                    isAir=key == "minecraft:air",
                    isBlock=not key.endswith(("sword", "helmet")),
                    isItem=key != "minecraft:air",
                    isSolid=key in ("minecraft:stone", "minecraft:oak_stairs"),
                )
                for key in self.materials
            ],
        )

    def getEntityTypes(self, request, context):
        self._record("getEntityTypes", request)
        return pb.EntityTypeResponse(
            status=OK,
            types=[
                pb.EntityTypeResponse.EntityType(key=key, isSpawnable=spawnable)
                for key, spawnable in ENTITY_TYPES.items()
            ],
        )

    # --- commands and chat ------------------------------------------------------------------

    def runCommand(self, request, context):
        self._record("runCommand", request)
        return OK

    def runCommandWithOptions(self, request, context):
        self._record("runCommandWithOptions", request)
        output = self.command_output.get(request.command, "") if request.output else ""
        return pb.CommandResponse(status=OK, output=output)

    def postToChat(self, request, context):
        self._record("postToChat", request)
        if request.HasField("player") and request.player.name not in self.players:
            return _status(pb.PLAYER_NOT_FOUND, request.player.name)
        return OK

    # --- worlds and blocks ------------------------------------------------------------------

    def accessWorlds(self, request, context):
        self._record("accessWorlds", request)
        if not request.worlds:
            return pb.WorldResponse(
                status=OK,
                worlds=[
                    pb.World(name=name, info=pb.WorldInfo(key=key, pvp=self.pvp[name]))
                    for name, key in WORLDS
                ],
            )
        response = pb.WorldResponse(status=OK)
        for world in request.worlds:
            if world.name not in self.pvp:
                return pb.WorldResponse(status=_status(pb.WORLD_NOT_FOUND, world.name))
            if world.HasField("info"):
                self.pvp[world.name] = world.info.pvp
            # like plugin 2.3: named worlds are answered without WorldInfo
            response.worlds.append(pb.World(name=world.name))
        return response

    def getHeight(self, request, context):
        self._record("getHeight", request)
        world = self._world_name(request.world, request.HasField("world"))
        if world is None:
            return pb.HeightResponse(status=_status(pb.WORLD_NOT_FOUND, request.world.name))
        ys = [y for (w, x, y, z) in self.blocks if (w, x, z) == (world, request.x, request.z)]
        y = max(ys, default=63)
        block_type = self.blocks.get((world, request.x, y, request.z), ("minecraft:stone", ""))[0]
        return pb.HeightResponse(
            status=OK,
            block=pb.Block(
                info=pb.BlockInfo(blockType=block_type.removeprefix("minecraft:")),
                world=pb.World(name=world),
                pos=pb.Vec3(x=request.x, y=y, z=request.z),
            ),
        )

    def getBlock(self, request, context):
        self._record("getBlock", request)
        world = self._world_name(request.world, request.HasField("world"))
        if world is None:
            return pb.BlockResponse(status=_status(pb.WORLD_NOT_FOUND, request.world.name))
        key = (world, request.pos.x, request.pos.y, request.pos.z)
        block_type, data = self.blocks.get(key, ("minecraft:air", ""))
        info = pb.BlockInfo(blockType=block_type)
        if request.withData:
            info.blockData = data
        return pb.BlockResponse(status=OK, info=info)

    def _set(self, method: str, request, positions) -> pb.Status:
        self._record(method, request)
        if not request.HasField("info"):
            return _status(pb.MISSING_ARGUMENT, "Block.info")
        block_type = request.info.blockType
        if not block_type.startswith("minecraft:"):
            block_type = "minecraft:" + block_type
        if block_type not in self.materials:
            return _status(pb.BLOCK_TYPE_NOT_FOUND, request.info.blockType)
        world = self._world_name(request.world, request.HasField("world"))
        if world is None:
            return _status(pb.WORLD_NOT_FOUND, request.world.name)
        for x, y, z in positions:
            self.blocks[(world, x, y, z)] = (block_type, request.info.blockData)
        return OK

    def setBlock(self, request, context):
        p = request.pos
        return self._set("setBlock", request, [(p.x, p.y, p.z)])

    def setBlocks(self, request, context):
        return self._set("setBlocks", request, [(p.x, p.y, p.z) for p in request.pos])

    def setBlockCube(self, request, context):
        if len(request.pos) != 2:
            self._record("setBlockCube", request)
            return _status(pb.INVALID_ARGUMENT, "Blocks.pos")
        a, b = request.pos
        positions = [
            (x, y, z)
            for x in range(min(a.x, b.x), max(a.x, b.x) + 1)
            for y in range(min(a.y, b.y), max(a.y, b.y) + 1)
            for z in range(min(a.z, b.z), max(a.z, b.z) + 1)
        ]
        return self._set("setBlockCube", request, positions)

    # --- players ----------------------------------------------------------------------------

    @staticmethod
    def _player_pb(player: FakePlayer, with_location: bool) -> pb.Player:
        if not with_location:
            return pb.Player(name=player.name)
        x, y, z = player.pos
        return pb.Player(
            name=player.name,
            location=pb.EntityLocation(
                world=pb.World(name=player.world),
                pos=pb.Vec3f(x=x, y=y, z=z),
                orientation=pb.EntityOrientation(yaw=player.yaw, pitch=player.pitch),
            ),
        )

    def _find_player(self, name: str) -> FakePlayer | None:
        # like Bukkit.getPlayer: exact match first, then case-insensitive prefix match
        if name in self.players:
            return self.players[name]
        for player in self.players.values():
            if player.name.lower().startswith(name.lower()):
                return player
        return None

    def getPlayers(self, request, context):
        self._record("getPlayers", request)
        if not request.names:
            found = list(self.players.values())
        else:
            found = []
            for name in request.names:
                player = self._find_player(name)
                if player is None:
                    return pb.PlayerResponse(status=_status(pb.PLAYER_NOT_FOUND, name))
                found.append(player)
        return pb.PlayerResponse(
            status=OK, players=[self._player_pb(p, request.withLocations) for p in found]
        )

    def setPlayer(self, request, context):
        self._record("setPlayer", request)
        player = self._find_player(request.name)
        if player is None:
            return _status(pb.PLAYER_NOT_FOUND, request.name)
        if not request.HasField("location"):
            return _status(pb.MISSING_ARGUMENT, "Player.location")
        loc = request.location
        if loc.HasField("world"):
            if loc.world.name not in self.pvp:
                return _status(pb.WORLD_NOT_FOUND, loc.world.name)
            player.world = loc.world.name
        if loc.HasField("pos"):
            player.pos = (loc.pos.x, loc.pos.y, loc.pos.z)
        if loc.HasField("orientation"):
            player.yaw, player.pitch = loc.orientation.yaw, loc.orientation.pitch
        return OK

    # --- entities ---------------------------------------------------------------------------

    @staticmethod
    def _entity_type(name: str) -> str | None:
        key = name if ":" in name else "minecraft:" + name
        return key if key in ENTITY_TYPES else None

    def spawnEntity(self, request, context):
        self._record("spawnEntity", request)
        if not request.HasField("location") or not request.location.HasField("pos"):
            return pb.SpawnedEntityResponse(status=_status(pb.MISSING_ARGUMENT, "Entity.location"))
        world = self._world_name(request.location.world, request.location.HasField("world"))
        if world is None:
            return pb.SpawnedEntityResponse(
                status=_status(pb.WORLD_NOT_FOUND, request.location.world.name)
            )
        key = self._entity_type(request.type)
        if key is None:
            return pb.SpawnedEntityResponse(status=_status(pb.ENTITY_TYPE_NOT_FOUND, request.type))
        if not ENTITY_TYPES[key]:
            return pb.SpawnedEntityResponse(status=_status(pb.ENTITY_NOT_SPAWNABLE, request.type))
        # deterministic ids, so recorded requests that contain them are stable
        entity_id = str(uuid.UUID(int=len(self.entities) + 1))
        p = request.location.pos
        type_name = key.removeprefix("minecraft:")
        self.entities[entity_id] = FakeEntity(entity_id, type_name, world, (p.x, p.y, p.z))
        return pb.SpawnedEntityResponse(status=OK, entity=pb.Entity(id=entity_id, type=type_name))

    def setEntity(self, request, context):
        self._record("setEntity", request)
        entity = self.entities.get(request.id)
        if entity is None:
            return _status(pb.ENTITY_NOT_FOUND, request.id)
        loc = request.location
        if loc.HasField("world"):
            entity.world = loc.world.name
        if loc.HasField("pos"):
            entity.pos = (loc.pos.x, loc.pos.y, loc.pos.z)
        if loc.HasField("orientation"):
            entity.yaw, entity.pitch = loc.orientation.yaw, loc.orientation.pitch
        return OK

    def getEntities(self, request, context):
        self._record("getEntities", request)
        if request.HasField("specific"):
            found = [
                self.entities[e.id] for e in request.specific.entities if e.id in self.entities
            ]
        elif request.HasField("worldwide"):
            part = request.worldwide
            world = self._world_name(part.world, part.HasField("world"))
            if world is None:
                return pb.EntityResponse(status=_status(pb.WORLD_NOT_FOUND, part.world.name))
            found = [e for e in self.entities.values() if e.world == world]
            if part.type:
                key = self._entity_type(part.type)
                if key is None:
                    return pb.EntityResponse(status=_status(pb.ENTITY_TYPE_NOT_FOUND, part.type))
                found = [e for e in found if e.type == key.removeprefix("minecraft:")]
        else:
            return pb.EntityResponse(
                status=_status(pb.MISSING_ARGUMENT, "Request.[specific/worldwide]")
            )
        result = []
        for e in found:
            entity = pb.Entity(id=e.id, type=e.type)
            if request.withLocations:
                x, y, z = e.pos
                entity.location.CopyFrom(
                    pb.EntityLocation(
                        world=pb.World(name=e.world),
                        pos=pb.Vec3f(x=x, y=y, z=z),
                        orientation=pb.EntityOrientation(yaw=e.yaw, pitch=e.pitch),
                    )
                )
            result.append(entity)
        return pb.EntityResponse(status=OK, entities=result)

    # --- events -----------------------------------------------------------------------------

    def event_queue(self, event_type: int) -> queue.Queue[pb.Event | None]:
        return self.events.setdefault(event_type, queue.Queue())

    def push_event(self, event: pb.Event) -> None:
        """Deliver an event to the open (or next) stream of its type."""
        self.event_queue(event.type).put(event)

    def getEventStream(self, request, context):
        self._record("getEventStream", request)
        events = self.event_queue(request.eventType)
        while context.is_active():
            try:
                event = events.get(timeout=0.05)
            except queue.Empty:
                continue
            if event is None:  # end of stream
                return
            yield event


def _generic_handler(servicer: FakeMinecraft) -> grpc.GenericRpcHandler:
    """Handlers for all RPCs of the service, built from its descriptor. The generated
    add_MinecraftServicer_to_server needs grpcio >= 1.64 (add_registered_method_handlers), but the
    test matrix also covers older grpcio versions."""
    service = pb.DESCRIPTOR.services_by_name["Minecraft"]
    handlers = {}
    for method in service.methods:
        request_class = getattr(pb, method.input_type.name)
        func = getattr(servicer, method.name)
        # streaming RPCs are the generator methods (MethodDescriptor.server_streaming needs
        # protobuf >= 4.24, the matrix also covers older versions)
        make = (
            grpc.unary_stream_rpc_method_handler
            if inspect.isgeneratorfunction(func)
            else grpc.unary_unary_rpc_method_handler
        )
        handlers[method.name] = make(
            func,
            request_deserializer=request_class.FromString,
            response_serializer=lambda message: message.SerializeToString(),
        )
    return grpc.method_handlers_generic_handler(service.full_name, handlers)


class FakeServer:
    """A running gRPC server with a :class:`FakeMinecraft` servicer on a free local port."""

    def __init__(self) -> None:
        self.servicer = FakeMinecraft()
        self._server = grpc.server(futures.ThreadPoolExecutor(max_workers=8))
        self._server.add_generic_rpc_handlers((_generic_handler(self.servicer),))
        self.port = self._server.add_insecure_port("localhost:0")
        self._server.start()

    def stop(self) -> None:
        for events in self.servicer.events.values():
            events.put(None)
        self._server.stop(grace=None)
