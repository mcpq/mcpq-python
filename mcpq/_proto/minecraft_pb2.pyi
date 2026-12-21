from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Iterable as _Iterable, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class StatusCode(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    OK: _ClassVar[StatusCode]
    UNKNOWN_ERROR: _ClassVar[StatusCode]
    MISSING_ARGUMENT: _ClassVar[StatusCode]
    INVALID_ARGUMENT: _ClassVar[StatusCode]
    NOT_IMPLEMENTED: _ClassVar[StatusCode]
    WORLD_NOT_FOUND: _ClassVar[StatusCode]
    PLAYER_NOT_FOUND: _ClassVar[StatusCode]
    BLOCK_TYPE_NOT_FOUND: _ClassVar[StatusCode]
    ENTITY_TYPE_NOT_FOUND: _ClassVar[StatusCode]
    ENTITY_NOT_SPAWNABLE: _ClassVar[StatusCode]
    ENTITY_NOT_FOUND: _ClassVar[StatusCode]

class EventType(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    EVENT_NONE: _ClassVar[EventType]
    EVENT_PLAYER_JOIN: _ClassVar[EventType]
    EVENT_PLAYER_LEAVE: _ClassVar[EventType]
    EVENT_PLAYER_DEATH: _ClassVar[EventType]
    EVENT_CHAT_MESSAGE: _ClassVar[EventType]
    EVENT_BLOCK_HIT: _ClassVar[EventType]
    EVENT_PROJECTILE_HIT: _ClassVar[EventType]
OK: StatusCode
UNKNOWN_ERROR: StatusCode
MISSING_ARGUMENT: StatusCode
INVALID_ARGUMENT: StatusCode
NOT_IMPLEMENTED: StatusCode
WORLD_NOT_FOUND: StatusCode
PLAYER_NOT_FOUND: StatusCode
BLOCK_TYPE_NOT_FOUND: StatusCode
ENTITY_TYPE_NOT_FOUND: StatusCode
ENTITY_NOT_SPAWNABLE: StatusCode
ENTITY_NOT_FOUND: StatusCode
EVENT_NONE: EventType
EVENT_PLAYER_JOIN: EventType
EVENT_PLAYER_LEAVE: EventType
EVENT_PLAYER_DEATH: EventType
EVENT_CHAT_MESSAGE: EventType
EVENT_BLOCK_HIT: EventType
EVENT_PROJECTILE_HIT: EventType

class Empty(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class Status(_message.Message):
    __slots__ = ("code", "extra")
    CODE_FIELD_NUMBER: _ClassVar[int]
    EXTRA_FIELD_NUMBER: _ClassVar[int]
    code: StatusCode
    extra: str
    def __init__(self, code: _Optional[_Union[StatusCode, str]] = ..., extra: _Optional[str] = ...) -> None: ...

class Message(_message.Message):
    __slots__ = ("text",)
    TEXT_FIELD_NUMBER: _ClassVar[int]
    text: str
    def __init__(self, text: _Optional[str] = ...) -> None: ...

class Vec3(_message.Message):
    __slots__ = ("x", "y", "z")
    X_FIELD_NUMBER: _ClassVar[int]
    Y_FIELD_NUMBER: _ClassVar[int]
    Z_FIELD_NUMBER: _ClassVar[int]
    x: int
    y: int
    z: int
    def __init__(self, x: _Optional[int] = ..., y: _Optional[int] = ..., z: _Optional[int] = ...) -> None: ...

class Vec3f(_message.Message):
    __slots__ = ("x", "y", "z")
    X_FIELD_NUMBER: _ClassVar[int]
    Y_FIELD_NUMBER: _ClassVar[int]
    Z_FIELD_NUMBER: _ClassVar[int]
    x: float
    y: float
    z: float
    def __init__(self, x: _Optional[float] = ..., y: _Optional[float] = ..., z: _Optional[float] = ...) -> None: ...

class BlockInfo(_message.Message):
    __slots__ = ("blockType", "nbt", "blockData")
    BLOCKTYPE_FIELD_NUMBER: _ClassVar[int]
    NBT_FIELD_NUMBER: _ClassVar[int]
    BLOCKDATA_FIELD_NUMBER: _ClassVar[int]
    blockType: str
    nbt: NBT
    blockData: str
    def __init__(self, blockType: _Optional[str] = ..., nbt: _Optional[_Union[NBT, _Mapping]] = ..., blockData: _Optional[str] = ...) -> None: ...

class NBT(_message.Message):
    __slots__ = ("snbt",)
    SNBT_FIELD_NUMBER: _ClassVar[int]
    snbt: str
    def __init__(self, snbt: _Optional[str] = ...) -> None: ...

class Block(_message.Message):
    __slots__ = ("info", "world", "pos")
    INFO_FIELD_NUMBER: _ClassVar[int]
    WORLD_FIELD_NUMBER: _ClassVar[int]
    POS_FIELD_NUMBER: _ClassVar[int]
    info: BlockInfo
    world: World
    pos: Vec3
    def __init__(self, info: _Optional[_Union[BlockInfo, _Mapping]] = ..., world: _Optional[_Union[World, _Mapping]] = ..., pos: _Optional[_Union[Vec3, _Mapping]] = ...) -> None: ...

class Blocks(_message.Message):
    __slots__ = ("info", "world", "pos")
    INFO_FIELD_NUMBER: _ClassVar[int]
    WORLD_FIELD_NUMBER: _ClassVar[int]
    POS_FIELD_NUMBER: _ClassVar[int]
    info: BlockInfo
    world: World
    pos: _containers.RepeatedCompositeFieldContainer[Vec3]
    def __init__(self, info: _Optional[_Union[BlockInfo, _Mapping]] = ..., world: _Optional[_Union[World, _Mapping]] = ..., pos: _Optional[_Iterable[_Union[Vec3, _Mapping]]] = ...) -> None: ...

class World(_message.Message):
    __slots__ = ("name", "info")
    NAME_FIELD_NUMBER: _ClassVar[int]
    INFO_FIELD_NUMBER: _ClassVar[int]
    name: str
    info: WorldInfo
    def __init__(self, name: _Optional[str] = ..., info: _Optional[_Union[WorldInfo, _Mapping]] = ...) -> None: ...

class WorldInfo(_message.Message):
    __slots__ = ("key", "pvp")
    KEY_FIELD_NUMBER: _ClassVar[int]
    PVP_FIELD_NUMBER: _ClassVar[int]
    key: str
    pvp: bool
    def __init__(self, key: _Optional[str] = ..., pvp: bool = ...) -> None: ...

class EntityOrientation(_message.Message):
    __slots__ = ("yaw", "pitch")
    YAW_FIELD_NUMBER: _ClassVar[int]
    PITCH_FIELD_NUMBER: _ClassVar[int]
    yaw: float
    pitch: float
    def __init__(self, yaw: _Optional[float] = ..., pitch: _Optional[float] = ...) -> None: ...

class EntityLocation(_message.Message):
    __slots__ = ("world", "pos", "orientation")
    WORLD_FIELD_NUMBER: _ClassVar[int]
    POS_FIELD_NUMBER: _ClassVar[int]
    ORIENTATION_FIELD_NUMBER: _ClassVar[int]
    world: World
    pos: Vec3f
    orientation: EntityOrientation
    def __init__(self, world: _Optional[_Union[World, _Mapping]] = ..., pos: _Optional[_Union[Vec3f, _Mapping]] = ..., orientation: _Optional[_Union[EntityOrientation, _Mapping]] = ...) -> None: ...

class Player(_message.Message):
    __slots__ = ("name", "location")
    NAME_FIELD_NUMBER: _ClassVar[int]
    LOCATION_FIELD_NUMBER: _ClassVar[int]
    name: str
    location: EntityLocation
    def __init__(self, name: _Optional[str] = ..., location: _Optional[_Union[EntityLocation, _Mapping]] = ...) -> None: ...

class Entity(_message.Message):
    __slots__ = ("id", "type", "location")
    ID_FIELD_NUMBER: _ClassVar[int]
    TYPE_FIELD_NUMBER: _ClassVar[int]
    LOCATION_FIELD_NUMBER: _ClassVar[int]
    id: str
    type: str
    location: EntityLocation
    def __init__(self, id: _Optional[str] = ..., type: _Optional[str] = ..., location: _Optional[_Union[EntityLocation, _Mapping]] = ...) -> None: ...

class EventStreamRequest(_message.Message):
    __slots__ = ("eventType",)
    EVENTTYPE_FIELD_NUMBER: _ClassVar[int]
    eventType: EventType
    def __init__(self, eventType: _Optional[_Union[EventType, str]] = ...) -> None: ...

class Event(_message.Message):
    __slots__ = ("type", "error", "playerMsg", "blockHit", "projectileHit")
    class PlayerAndMessage(_message.Message):
        __slots__ = ("trigger", "message")
        TRIGGER_FIELD_NUMBER: _ClassVar[int]
        MESSAGE_FIELD_NUMBER: _ClassVar[int]
        trigger: Player
        message: str
        def __init__(self, trigger: _Optional[_Union[Player, _Mapping]] = ..., message: _Optional[str] = ...) -> None: ...
    class BlockHit(_message.Message):
        __slots__ = ("trigger", "right_hand", "item_type", "pos", "face")
        TRIGGER_FIELD_NUMBER: _ClassVar[int]
        RIGHT_HAND_FIELD_NUMBER: _ClassVar[int]
        ITEM_TYPE_FIELD_NUMBER: _ClassVar[int]
        POS_FIELD_NUMBER: _ClassVar[int]
        FACE_FIELD_NUMBER: _ClassVar[int]
        trigger: Player
        right_hand: bool
        item_type: str
        pos: Vec3
        face: str
        def __init__(self, trigger: _Optional[_Union[Player, _Mapping]] = ..., right_hand: bool = ..., item_type: _Optional[str] = ..., pos: _Optional[_Union[Vec3, _Mapping]] = ..., face: _Optional[str] = ...) -> None: ...
    class ProjectileHit(_message.Message):
        __slots__ = ("trigger", "projectile", "pos", "face", "player", "entity", "block")
        TRIGGER_FIELD_NUMBER: _ClassVar[int]
        PROJECTILE_FIELD_NUMBER: _ClassVar[int]
        POS_FIELD_NUMBER: _ClassVar[int]
        FACE_FIELD_NUMBER: _ClassVar[int]
        PLAYER_FIELD_NUMBER: _ClassVar[int]
        ENTITY_FIELD_NUMBER: _ClassVar[int]
        BLOCK_FIELD_NUMBER: _ClassVar[int]
        trigger: Player
        projectile: str
        pos: Vec3
        face: str
        player: Player
        entity: Entity
        block: str
        def __init__(self, trigger: _Optional[_Union[Player, _Mapping]] = ..., projectile: _Optional[str] = ..., pos: _Optional[_Union[Vec3, _Mapping]] = ..., face: _Optional[str] = ..., player: _Optional[_Union[Player, _Mapping]] = ..., entity: _Optional[_Union[Entity, _Mapping]] = ..., block: _Optional[str] = ...) -> None: ...
    TYPE_FIELD_NUMBER: _ClassVar[int]
    ERROR_FIELD_NUMBER: _ClassVar[int]
    PLAYERMSG_FIELD_NUMBER: _ClassVar[int]
    BLOCKHIT_FIELD_NUMBER: _ClassVar[int]
    PROJECTILEHIT_FIELD_NUMBER: _ClassVar[int]
    type: EventType
    error: Status
    playerMsg: Event.PlayerAndMessage
    blockHit: Event.BlockHit
    projectileHit: Event.ProjectileHit
    def __init__(self, type: _Optional[_Union[EventType, str]] = ..., error: _Optional[_Union[Status, _Mapping]] = ..., playerMsg: _Optional[_Union[Event.PlayerAndMessage, _Mapping]] = ..., blockHit: _Optional[_Union[Event.BlockHit, _Mapping]] = ..., projectileHit: _Optional[_Union[Event.ProjectileHit, _Mapping]] = ...) -> None: ...

class ServerInfoRequest(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class ServerInfoResponse(_message.Message):
    __slots__ = ("status", "mcVersion", "mcpqVersion", "serverVersion")
    STATUS_FIELD_NUMBER: _ClassVar[int]
    MCVERSION_FIELD_NUMBER: _ClassVar[int]
    MCPQVERSION_FIELD_NUMBER: _ClassVar[int]
    SERVERVERSION_FIELD_NUMBER: _ClassVar[int]
    status: Status
    mcVersion: str
    mcpqVersion: str
    serverVersion: str
    def __init__(self, status: _Optional[_Union[Status, _Mapping]] = ..., mcVersion: _Optional[str] = ..., mcpqVersion: _Optional[str] = ..., serverVersion: _Optional[str] = ...) -> None: ...

class MaterialRequest(_message.Message):
    __slots__ = ("only_keys",)
    ONLY_KEYS_FIELD_NUMBER: _ClassVar[int]
    only_keys: bool
    def __init__(self, only_keys: bool = ...) -> None: ...

class MaterialResponse(_message.Message):
    __slots__ = ("status", "materials")
    class Material(_message.Message):
        __slots__ = ("key", "isAir", "isBlock", "isBurnable", "isEdible", "isFlammable", "isFuel", "isInteractable", "isItem", "isOccluding", "isSolid", "hasGravity")
        KEY_FIELD_NUMBER: _ClassVar[int]
        ISAIR_FIELD_NUMBER: _ClassVar[int]
        ISBLOCK_FIELD_NUMBER: _ClassVar[int]
        ISBURNABLE_FIELD_NUMBER: _ClassVar[int]
        ISEDIBLE_FIELD_NUMBER: _ClassVar[int]
        ISFLAMMABLE_FIELD_NUMBER: _ClassVar[int]
        ISFUEL_FIELD_NUMBER: _ClassVar[int]
        ISINTERACTABLE_FIELD_NUMBER: _ClassVar[int]
        ISITEM_FIELD_NUMBER: _ClassVar[int]
        ISOCCLUDING_FIELD_NUMBER: _ClassVar[int]
        ISSOLID_FIELD_NUMBER: _ClassVar[int]
        HASGRAVITY_FIELD_NUMBER: _ClassVar[int]
        key: str
        isAir: bool
        isBlock: bool
        isBurnable: bool
        isEdible: bool
        isFlammable: bool
        isFuel: bool
        isInteractable: bool
        isItem: bool
        isOccluding: bool
        isSolid: bool
        hasGravity: bool
        def __init__(self, key: _Optional[str] = ..., isAir: bool = ..., isBlock: bool = ..., isBurnable: bool = ..., isEdible: bool = ..., isFlammable: bool = ..., isFuel: bool = ..., isInteractable: bool = ..., isItem: bool = ..., isOccluding: bool = ..., isSolid: bool = ..., hasGravity: bool = ...) -> None: ...
    STATUS_FIELD_NUMBER: _ClassVar[int]
    MATERIALS_FIELD_NUMBER: _ClassVar[int]
    status: Status
    materials: _containers.RepeatedCompositeFieldContainer[MaterialResponse.Material]
    def __init__(self, status: _Optional[_Union[Status, _Mapping]] = ..., materials: _Optional[_Iterable[_Union[MaterialResponse.Material, _Mapping]]] = ...) -> None: ...

class EntityTypeRequest(_message.Message):
    __slots__ = ("only_keys",)
    ONLY_KEYS_FIELD_NUMBER: _ClassVar[int]
    only_keys: bool
    def __init__(self, only_keys: bool = ...) -> None: ...

class EntityTypeResponse(_message.Message):
    __slots__ = ("status", "types")
    class EntityType(_message.Message):
        __slots__ = ("key", "isSpawnable")
        KEY_FIELD_NUMBER: _ClassVar[int]
        ISSPAWNABLE_FIELD_NUMBER: _ClassVar[int]
        key: str
        isSpawnable: bool
        def __init__(self, key: _Optional[str] = ..., isSpawnable: bool = ...) -> None: ...
    STATUS_FIELD_NUMBER: _ClassVar[int]
    TYPES_FIELD_NUMBER: _ClassVar[int]
    status: Status
    types: _containers.RepeatedCompositeFieldContainer[EntityTypeResponse.EntityType]
    def __init__(self, status: _Optional[_Union[Status, _Mapping]] = ..., types: _Optional[_Iterable[_Union[EntityTypeResponse.EntityType, _Mapping]]] = ...) -> None: ...

class CommandRequest(_message.Message):
    __slots__ = ("command", "blocking", "output")
    COMMAND_FIELD_NUMBER: _ClassVar[int]
    BLOCKING_FIELD_NUMBER: _ClassVar[int]
    OUTPUT_FIELD_NUMBER: _ClassVar[int]
    command: str
    blocking: bool
    output: bool
    def __init__(self, command: _Optional[str] = ..., blocking: bool = ..., output: bool = ...) -> None: ...

class CommandResponse(_message.Message):
    __slots__ = ("status", "output")
    STATUS_FIELD_NUMBER: _ClassVar[int]
    OUTPUT_FIELD_NUMBER: _ClassVar[int]
    status: Status
    output: str
    def __init__(self, status: _Optional[_Union[Status, _Mapping]] = ..., output: _Optional[str] = ...) -> None: ...

class ChatPostRequest(_message.Message):
    __slots__ = ("message", "player")
    MESSAGE_FIELD_NUMBER: _ClassVar[int]
    PLAYER_FIELD_NUMBER: _ClassVar[int]
    message: str
    player: Player
    def __init__(self, message: _Optional[str] = ..., player: _Optional[_Union[Player, _Mapping]] = ...) -> None: ...

class WorldRequest(_message.Message):
    __slots__ = ("worlds",)
    WORLDS_FIELD_NUMBER: _ClassVar[int]
    worlds: _containers.RepeatedCompositeFieldContainer[World]
    def __init__(self, worlds: _Optional[_Iterable[_Union[World, _Mapping]]] = ...) -> None: ...

class WorldResponse(_message.Message):
    __slots__ = ("status", "worlds")
    STATUS_FIELD_NUMBER: _ClassVar[int]
    WORLDS_FIELD_NUMBER: _ClassVar[int]
    status: Status
    worlds: _containers.RepeatedCompositeFieldContainer[World]
    def __init__(self, status: _Optional[_Union[Status, _Mapping]] = ..., worlds: _Optional[_Iterable[_Union[World, _Mapping]]] = ...) -> None: ...

class HeightRequest(_message.Message):
    __slots__ = ("world", "x", "z")
    WORLD_FIELD_NUMBER: _ClassVar[int]
    X_FIELD_NUMBER: _ClassVar[int]
    Z_FIELD_NUMBER: _ClassVar[int]
    world: World
    x: int
    z: int
    def __init__(self, world: _Optional[_Union[World, _Mapping]] = ..., x: _Optional[int] = ..., z: _Optional[int] = ...) -> None: ...

class HeightResponse(_message.Message):
    __slots__ = ("status", "block")
    STATUS_FIELD_NUMBER: _ClassVar[int]
    BLOCK_FIELD_NUMBER: _ClassVar[int]
    status: Status
    block: Block
    def __init__(self, status: _Optional[_Union[Status, _Mapping]] = ..., block: _Optional[_Union[Block, _Mapping]] = ...) -> None: ...

class BlockRequest(_message.Message):
    __slots__ = ("pos", "world", "withData")
    POS_FIELD_NUMBER: _ClassVar[int]
    WORLD_FIELD_NUMBER: _ClassVar[int]
    WITHDATA_FIELD_NUMBER: _ClassVar[int]
    pos: Vec3
    world: World
    withData: bool
    def __init__(self, pos: _Optional[_Union[Vec3, _Mapping]] = ..., world: _Optional[_Union[World, _Mapping]] = ..., withData: bool = ...) -> None: ...

class BlockResponse(_message.Message):
    __slots__ = ("status", "info")
    STATUS_FIELD_NUMBER: _ClassVar[int]
    INFO_FIELD_NUMBER: _ClassVar[int]
    status: Status
    info: BlockInfo
    def __init__(self, status: _Optional[_Union[Status, _Mapping]] = ..., info: _Optional[_Union[BlockInfo, _Mapping]] = ...) -> None: ...

class PlayerRequest(_message.Message):
    __slots__ = ("names", "withLocations")
    NAMES_FIELD_NUMBER: _ClassVar[int]
    WITHLOCATIONS_FIELD_NUMBER: _ClassVar[int]
    names: _containers.RepeatedScalarFieldContainer[str]
    withLocations: bool
    def __init__(self, names: _Optional[_Iterable[str]] = ..., withLocations: bool = ...) -> None: ...

class PlayerResponse(_message.Message):
    __slots__ = ("status", "players")
    STATUS_FIELD_NUMBER: _ClassVar[int]
    PLAYERS_FIELD_NUMBER: _ClassVar[int]
    status: Status
    players: _containers.RepeatedCompositeFieldContainer[Player]
    def __init__(self, status: _Optional[_Union[Status, _Mapping]] = ..., players: _Optional[_Iterable[_Union[Player, _Mapping]]] = ...) -> None: ...

class SpawnedEntityResponse(_message.Message):
    __slots__ = ("status", "entity")
    STATUS_FIELD_NUMBER: _ClassVar[int]
    ENTITY_FIELD_NUMBER: _ClassVar[int]
    status: Status
    entity: Entity
    def __init__(self, status: _Optional[_Union[Status, _Mapping]] = ..., entity: _Optional[_Union[Entity, _Mapping]] = ...) -> None: ...

class EntityRequest(_message.Message):
    __slots__ = ("specific", "worldwide", "withLocations")
    class SpecificEntities(_message.Message):
        __slots__ = ("entities",)
        ENTITIES_FIELD_NUMBER: _ClassVar[int]
        entities: _containers.RepeatedCompositeFieldContainer[Entity]
        def __init__(self, entities: _Optional[_Iterable[_Union[Entity, _Mapping]]] = ...) -> None: ...
    class WorldEntities(_message.Message):
        __slots__ = ("world", "type", "includeNotSpawnable")
        WORLD_FIELD_NUMBER: _ClassVar[int]
        TYPE_FIELD_NUMBER: _ClassVar[int]
        INCLUDENOTSPAWNABLE_FIELD_NUMBER: _ClassVar[int]
        world: World
        type: str
        includeNotSpawnable: bool
        def __init__(self, world: _Optional[_Union[World, _Mapping]] = ..., type: _Optional[str] = ..., includeNotSpawnable: bool = ...) -> None: ...
    SPECIFIC_FIELD_NUMBER: _ClassVar[int]
    WORLDWIDE_FIELD_NUMBER: _ClassVar[int]
    WITHLOCATIONS_FIELD_NUMBER: _ClassVar[int]
    specific: EntityRequest.SpecificEntities
    worldwide: EntityRequest.WorldEntities
    withLocations: bool
    def __init__(self, specific: _Optional[_Union[EntityRequest.SpecificEntities, _Mapping]] = ..., worldwide: _Optional[_Union[EntityRequest.WorldEntities, _Mapping]] = ..., withLocations: bool = ...) -> None: ...

class EntityResponse(_message.Message):
    __slots__ = ("status", "entities")
    STATUS_FIELD_NUMBER: _ClassVar[int]
    ENTITIES_FIELD_NUMBER: _ClassVar[int]
    status: Status
    entities: _containers.RepeatedCompositeFieldContainer[Entity]
    def __init__(self, status: _Optional[_Union[Status, _Mapping]] = ..., entities: _Optional[_Iterable[_Union[Entity, _Mapping]]] = ...) -> None: ...
