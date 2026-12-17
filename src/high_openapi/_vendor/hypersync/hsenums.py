from enum import Enum

class BaseResponse:
    @property
    def int_val(self):
        raise NotImplementedError

class Response(BaseResponse, Enum):
    CONNECTION_GBL = 1
    THROTTLING = 2
    ACK = 3
    SUBSCRIPTION = 4
    UNSUBSCRIPTION = 5
    DATA = 6
    CHANNEL_PAUSE = 7
    CHANNEL_RESUME = 8
    SNAPSHOT = 9
    OPC_SUBSCRIPTION = 10
    PING = 11
    CHANNEL_MODE = 12
    BATCH_SUBSCRIPTION = 15
    BATCH_UNSUBSCRIPTION = 16
    CHANNEL_UNSUBSCRIPTION = 17
    PONG = 13
    LOG = 14
    RECONNECTION_GBL = 18
    CLIENT_MSG = 20
    BATCH_CLEAR = -1

    UNKNOWN_TYPE = -999999
    # Distinct synthetic values (not -1) so Python's Enum does NOT alias these into
    # BATCH_CLEAR (the first -1 member). They are client-side category labels only —
    # never wire topicIds — so value_of() (called with real wire ids) never returns
    # them; the distinct values just keep .name correct (ERROR/INFO/CLOSE/...).
    INTERNAL_ERROR = -1001
    INFO = -1002
    ERROR = -1003
    CLOSE = -1004
    CHANNEL = -1005

    @property
    def int_val(self):
        return self.value

    @classmethod
    def value_of(cls, value):
        for e in cls:
            if e.value == value:
                return e
        return cls.UNKNOWN_TYPE

DATA_TOPIC_ID = -32500

class Response_20(BaseResponse, Enum):
    CONNECTION = -32501
    THROTTLING = -32502
    ACK = -32503
    SUBSCRIPTION = -32504
    UNSUBSCRIPTION = -32505
    ACK_NUMBER = -32506
    CHANNEL_PAUSE = -32507
    CHANNEL_RESUME = -32508
    SNAPSHOT = -32509
    OPC_SUBSCRIPTION = -32510
    PING = -32511
    CHANNEL_MODE = -32512
    BATCH_SUBSCRIPTION = -32515
    BATCH_UNSUBSCRIPTION = -32516
    CHANNEL_UNSUBSCRIPTION = -32517
    PONG = -32513
    LOG = -32514
    RECONNECTION = -32518
    CLIENT_MSG = -32520
    BATCH_CLEAR = -1

    UNKNOWN_TYPE = -999999
    # Distinct synthetic values (not -1) so Python's Enum does NOT alias these into
    # BATCH_CLEAR (the first -1 member). They are client-side category labels only —
    # never wire topicIds — so value_of() (called with real wire ids) never returns
    # them; the distinct values just keep .name correct (ERROR/INFO/CLOSE/...).
    INTERNAL_ERROR = -1001
    INFO = -1002
    ERROR = -1003
    CLOSE = -1004
    CHANNEL = -1005

    @property
    def int_val(self):
        return self.value

    @classmethod
    def value_of(cls, value):
        for e in cls:
            if e.value == value:
                return e
        return cls.UNKNOWN_TYPE

class ConnectionStatus(Enum):
    IN_PROGRESS = 0
    AUTH_IN_PROGRESS = 1
    CONNECTED = 2
    DISCONNECTED = 3

class ChannelModes(Enum):
    LITE = 76
    FULL = 70

    @property
    def int_val(self):
        return self.value

class UserTypes(Enum):
    NORMAL = 78
    MEDIUM = 77
    HIGH = 72
    PREMIUM = 80

    @property
    def int_val(self):
        return self.value

class FieldRules(Enum):
    UNMODIFIED = 0
    PRICE = 1
    QUANTITY = 2
    DATE = 3
    BASE_PRICE_ONLY = 4

    @property
    def int_val(self):
        return self.value

    @classmethod
    def value_of(cls, value):
        for e in cls:
            if e.value == value:
                return e
        return cls.UNMODIFIED

class SessionStatus(Enum):
    DEFAULT = -1
    NEW = 0
    JOIN = 1

    @property
    def int_val(self):
        return self.value

    @classmethod
    def value_of(cls, value):
        for e in cls:
            if e.value == value:
                return e
        return cls.DEFAULT

class ServerTypes(Enum):
    V10 = "v1.0"
    V15 = "v1.5"
    V20 = "v2.0"

    @property
    def val(self):
        return self.value

    @classmethod
    def value_of(cls, value):
        for e in cls:
            if e.value == value:
                return e
        return cls.V10

class FeedTypes(Enum):
    SCRIP = "sf"
    INDEX = "if"
    DEPTH = "dp"

    @property
    def val(self):
        return self.value

    @classmethod
    def value_of(cls, value):
        for e in cls:
            if e.value == value:
                return e
        return cls.SCRIP

class RequestAckStatus(Enum):
    OK = 75
    NOT_OK = 78

    @property
    def int_val(self):
        return self.value

class ResponseStatus(Enum):
    connSuccess = (200, "Connection successful", Response.CONNECTION_GBL)
    connFailed = (11001, "Connection failed, Invalid response from server", Response.CONNECTION_GBL)
    connUnableToConnect = (11003, "Unable to connect to the server", Response.CONNECTION_GBL)
    connInternalError = (11043, "Internal connection error", Response.ERROR)
    connCreationError = (11044, "Error in creating a connection", Response.ERROR)
    connClosedSuccess = (200, "Connection closed successfully", Response.CLOSE)
    connClosedAbnormally = (11006, "Connection closed abnormally", Response.CLOSE)
    reConnSuccess = (200, "ReConnection successful", Response.RECONNECTION_GBL)
    reConnFailed = (13000, "ReConnection failed", Response.RECONNECTION_GBL)
    subscriptionSuccess = (200, "Subscribe successful", Response.SUBSCRIPTION)
    subscriptionFailed = (11011, "Subscribe failed", Response.SUBSCRIPTION)
    unSubscriptionSuccess = (200, "Unsubscribe successful", Response.UNSUBSCRIPTION)
    unSubscriptionFailed = (11012, "Unsubscribe failed", Response.UNSUBSCRIPTION)
    snapshotSuccess = (200, "Snapshot successful", Response.SNAPSHOT)
    snapshotFailed = (11013, "Snapshot failed", Response.SNAPSHOT)
    channelPauseSuccess = (200, "Pause successful", Response.CHANNEL_PAUSE)
    channelPauseFailed = (11031, "Pause failed", Response.CHANNEL_PAUSE)
    channelResumeSuccess = (200, "Resume successful", Response.CHANNEL_RESUME)
    channelResumeFailed = (11032, "Resume failed", Response.CHANNEL_RESUME)
    channelModeSuccess = (200, "ChannelMode change successful", Response.CHANNEL_MODE)
    channelModeFailed = (12001, "ChannelMode change failed", Response.CHANNEL_MODE)
    optionChainSuccess = (200, "OptionChain subscribe successful", Response.OPC_SUBSCRIPTION)
    optionChainFailed = (11040, "OptionChain Subscribe failed", Response.OPC_SUBSCRIPTION)
    channelUnSubsSuccess = (200, "Channel unsubscribe successful", Response.CHANNEL_UNSUBSCRIPTION)
    channelUnSubsFailed = (12002, "Channel unsubscribe failed", Response.CHANNEL_UNSUBSCRIPTION)
    batchSubsSuccess = (200, "Batch subscribe successful", Response.BATCH_SUBSCRIPTION)
    batchSubsFailed = (12003, "Batch subscribe failed", Response.BATCH_SUBSCRIPTION)
    batchUnSubsSuccess = (200, "Batch unsubscribe successful", Response.BATCH_UNSUBSCRIPTION)
    batchUnSubsFailed = (12004, "Batch unsubscribe failed", Response.BATCH_UNSUBSCRIPTION)
    batchClearSuccessMsg = (200, "Batch cleared successfully", Response.BATCH_CLEAR)
    invalidData = (11034, "Invalid data", Response.INTERNAL_ERROR)
    invalidTopicData = (11033, "Invalid topic data", Response.ERROR)
    maxReqScripError = (11035, "Maximum scrips allowed per request limit exceeded.", Response.ERROR)
    maxConnScripError = (11036, "Maximum scrips allowed per connection limit exceeded.", Response.ERROR)
    maxScripError = (11035, "Maximum scrips allowed per request is 100", Response.ERROR)
    invalidDateFormat = (11041, "Invalid date format", Response.OPC_SUBSCRIPTION)
    connNotAvailableForReq = (11042, "Unable to send request, Connection is not available", Response.ERROR)
    clientMsgData = (200, "Message for client", Response.CLIENT_MSG)
    requestNotSupported = (12005, "Request not supported by the server", Response.INTERNAL_ERROR)
    unknownType = (12006, "Unknown response type", Response.UNKNOWN_TYPE)

    def __init__(self, status_code, message, response_type=Response.ERROR):
        self.status_code = status_code
        self.message = message
        self.response_type = response_type

class ResponseStatus_20(Enum):
    connSuccess = (200, "Connection successful", Response_20.CONNECTION)
    connFailed = (11001, "Connection failed, Invalid response from server", Response_20.CONNECTION)
    connUnableToConnect = (11003, "Unable to connect to the server", Response_20.CONNECTION)
    connInternalError = (11043, "Internal connection error", Response_20.ERROR)
    connCreationError = (11044, "Error in creating a connection", Response_20.ERROR)
    connClosedSuccess = (200, "Connection closed successfully", Response_20.CLOSE)
    connClosedAbnormally = (11006, "Connection closed abnormally", Response_20.CLOSE)
    reConnSuccess = (200, "ReConnection successful", Response_20.RECONNECTION)
    reConnFailed = (13000, "ReConnection failed", Response_20.RECONNECTION)
    subscriptionSuccess = (200, "Subscribe successful", Response_20.SUBSCRIPTION)
    subscriptionFailed = (11011, "Subscribe failed", Response_20.SUBSCRIPTION)
    unSubscriptionSuccess = (200, "Unsubscribe successful", Response_20.UNSUBSCRIPTION)
    unSubscriptionFailed = (11012, "Unsubscribe failed", Response_20.UNSUBSCRIPTION)
    snapshotSuccess = (200, "Snapshot successful", Response_20.SNAPSHOT)
    snapshotFailed = (11013, "Snapshot failed", Response_20.SNAPSHOT)
    channelPauseSuccess = (200, "Pause successful", Response_20.CHANNEL_PAUSE)
    channelPauseFailed = (11031, "Pause failed", Response_20.CHANNEL_PAUSE)
    channelResumeSuccess = (200, "Resume successful", Response_20.CHANNEL_RESUME)
    channelResumeFailed = (11032, "Resume failed", Response_20.CHANNEL_RESUME)
    channelModeSuccess = (200, "ChannelMode change successful", Response_20.CHANNEL_MODE)
    channelModeFailed = (12001, "ChannelMode change failed", Response_20.CHANNEL_MODE)
    optionChainSuccess = (200, "OptionChain subscribe successful", Response_20.OPC_SUBSCRIPTION)
    optionChainFailed = (11040, "OptionChain Subscribe failed", Response_20.OPC_SUBSCRIPTION)
    channelUnSubsSuccess = (200, "Channel unsubscribe successful", Response_20.CHANNEL_UNSUBSCRIPTION)
    channelUnSubsFailed = (12002, "Channel unsubscribe failed", Response_20.CHANNEL_UNSUBSCRIPTION)
    batchSubsSuccess = (200, "Batch subscribe successful", Response_20.BATCH_SUBSCRIPTION)
    batchSubsFailed = (12003, "Batch subscribe failed", Response_20.BATCH_SUBSCRIPTION)
    batchUnSubsSuccess = (200, "Batch unsubscribe successful", Response_20.BATCH_UNSUBSCRIPTION)
    batchUnSubsFailed = (12004, "Batch unsubscribe failed", Response_20.BATCH_UNSUBSCRIPTION)
    batchClearSuccessMsg = (200, "Batch cleared successfully", Response_20.BATCH_CLEAR)
    invalidData = (11034, "Invalid data", Response_20.INTERNAL_ERROR)
    invalidTopicData = (11033, "Invalid topic data", Response_20.ERROR)
    maxScripError = (11035, "Maximum scrips allowed per request is 100", Response_20.ERROR)
    invalidDateFormat = (11041, "Invalid date format", Response_20.OPC_SUBSCRIPTION)
    connNotAvailableForReq = (11042, "Unable to send request, Connection is not available", Response_20.ERROR)
    clientMsgData = (200, "Message for client", Response_20.CLIENT_MSG)
    requestNotSupported = (12005, "Request not supported by the server", Response_20.INTERNAL_ERROR)
    unknownType = (12006, "Unknown response type", Response_20.UNKNOWN_TYPE)

    def __init__(self, status_code, message, response_type=Response_20.ERROR):
        self.status_code = status_code
        self.message = message
        self.response_type = response_type

RESPONSE_TABLE = {
    Response.SUBSCRIPTION: {True: ResponseStatus.subscriptionSuccess, False: ResponseStatus.subscriptionFailed},
    Response.UNSUBSCRIPTION: {True: ResponseStatus.unSubscriptionSuccess, False: ResponseStatus.unSubscriptionFailed},
    Response.CHANNEL_MODE: {True: ResponseStatus.channelModeSuccess, False: ResponseStatus.channelModeFailed},
    Response.CHANNEL_RESUME: {True: ResponseStatus.channelResumeSuccess, False: ResponseStatus.channelResumeFailed},
    Response.CHANNEL_PAUSE: {True: ResponseStatus.channelPauseSuccess, False: ResponseStatus.channelPauseFailed},
    Response.SNAPSHOT: {True: ResponseStatus.snapshotSuccess, False: ResponseStatus.snapshotFailed},
    Response.OPC_SUBSCRIPTION: {True: ResponseStatus.optionChainSuccess, False: ResponseStatus.optionChainFailed},
    Response.BATCH_SUBSCRIPTION: {True: ResponseStatus.batchSubsSuccess, False: ResponseStatus.batchSubsFailed},
    Response.BATCH_UNSUBSCRIPTION: {True: ResponseStatus.batchUnSubsSuccess, False: ResponseStatus.batchUnSubsFailed},
    Response.CHANNEL_UNSUBSCRIPTION: {True: ResponseStatus.channelUnSubsSuccess, False: ResponseStatus.channelUnSubsFailed},
}

RESPONSE_TABLE_20 = {
    Response_20.SUBSCRIPTION: {True: ResponseStatus_20.subscriptionSuccess, False: ResponseStatus_20.subscriptionFailed},
    Response_20.UNSUBSCRIPTION: {True: ResponseStatus_20.unSubscriptionSuccess, False: ResponseStatus_20.unSubscriptionFailed},
    Response_20.CHANNEL_MODE: {True: ResponseStatus_20.channelModeSuccess, False: ResponseStatus_20.channelModeFailed},
    Response_20.CHANNEL_RESUME: {True: ResponseStatus_20.channelResumeSuccess, False: ResponseStatus_20.channelResumeFailed},
    Response_20.CHANNEL_PAUSE: {True: ResponseStatus_20.channelPauseSuccess, False: ResponseStatus_20.channelPauseFailed},
    Response_20.SNAPSHOT: {True: ResponseStatus_20.snapshotSuccess, False: ResponseStatus_20.snapshotFailed},
    Response_20.OPC_SUBSCRIPTION: {True: ResponseStatus_20.optionChainSuccess, False: ResponseStatus_20.optionChainFailed},
    Response_20.BATCH_SUBSCRIPTION: {True: ResponseStatus_20.batchSubsSuccess, False: ResponseStatus_20.batchSubsFailed},
    Response_20.BATCH_UNSUBSCRIPTION: {True: ResponseStatus_20.batchUnSubsSuccess, False: ResponseStatus_20.batchUnSubsFailed},
    Response_20.CHANNEL_UNSUBSCRIPTION: {True: ResponseStatus_20.channelUnSubsSuccess, False: ResponseStatus_20.channelUnSubsFailed},
}
