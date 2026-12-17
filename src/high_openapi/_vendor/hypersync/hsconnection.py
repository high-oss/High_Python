import threading
from .qumfxtxu import SBI18YbR
from .hslog import HSLog
from .hsenums import ConnectionStatus, UserTypes, FeedTypes, Response, Response_20, ResponseStatus, ChannelModes

class HSConnection:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(HSConnection, cls).__new__(cls)
                cls._instance._hs_socket = None
                cls._instance._mutex = threading.Lock()
        return cls._instance

    @classmethod
    def get_instance(cls):
        return cls()

    DEFAULT_PING_INTERVAL_IN_SECS = 30

    def connect(self, url, feed_listener, jwt, redis_key, is_secure=False, device_id=None, ping_interval_in_secs=DEFAULT_PING_INTERVAL_IN_SECS, user_type=UserTypes.NORMAL):
        self._connect(url, feed_listener, jwt, is_secure, ping_interval_in_secs, user_type, is_multi_token=True, redis_key=redis_key, device_id=device_id)

    def connect_with_x_access_token(self, url, feed_listener, x_access_token, src=None, is_secure=False, ping_interval_in_secs=DEFAULT_PING_INTERVAL_IN_SECS, user_type=UserTypes.NORMAL):
        self._connect(url, feed_listener, x_access_token, is_secure, ping_interval_in_secs, user_type, src=src)

    def _connect(self, url, feed_listener, token, is_secure, ping_interval_in_secs, user_type, is_multi_token=False, redis_key=None, device_id=None, src=None, is_reconnection=False):
        with self._mutex:
            try:
                if self._hs_socket:
                    self._hs_socket.disconnect()

                proto = "wss://" if is_secure else "ws://"
                self._hs_socket = SBI18YbR(f"{proto}{url}", feed_listener, ping_interval_in_secs, self._hs_socket if is_reconnection else None)
                self._hs_socket.status = ConnectionStatus.IN_PROGRESS
                self._hs_socket.connect(is_multi_token, token, redis_key, user_type, device_id, src, is_reconnection)
            except Exception as ex:
                HSLog.error("HSConnection._connect failed: %s" % ex)
                feed_listener.response(
                    ResponseStatus.connCreationError.status_code,
                    ResponseStatus.connCreationError.message,
                    ResponseStatus.connCreationError.response_type,
                    ex)

    def get_status(self):
        return self._hs_socket.status if self._hs_socket else ConnectionStatus.DISCONNECTED

    def disconnect(self):
        with self._mutex:
            try:
                if self._hs_socket:
                    self._hs_socket.disconnect(True)
            except Exception as ex:
                HSLog.warn("HSConnection.disconnect failed: %s" % ex)

    def reconnect(self, url, feed_listener, x_access_token, is_secure=False, ping_interval_in_secs=DEFAULT_PING_INTERVAL_IN_SECS, user_type=UserTypes.NORMAL):
        self._connect(url, feed_listener, x_access_token, is_secure, ping_interval_in_secs, user_type, is_reconnection=True)

    def subscribe_scrip(self, scrips, channel):
        if self._hs_socket:
            self._hs_socket.subscribe(list(scrips), channel, FeedTypes.SCRIP)

    def unsubscribe_scrip(self, scrips, channel):
        if self._hs_socket:
            self._hs_socket.unsubscribe(list(scrips), channel, FeedTypes.SCRIP)

    def subscribe_index(self, scrips, channel):
        if self._hs_socket:
            self._hs_socket.subscribe(list(scrips), channel, FeedTypes.INDEX)

    def unsubscribe_index(self, scrips, channel):
        if self._hs_socket:
            self._hs_socket.unsubscribe(list(scrips), channel, FeedTypes.INDEX)

    def subscribe_depth(self, scrips, channel):
        if self._hs_socket:
            self._hs_socket.subscribe(list(scrips), channel, FeedTypes.DEPTH)

    def unsubscribe_depth(self, scrips, channel):
        if self._hs_socket:
            self._hs_socket.unsubscribe(list(scrips), channel, FeedTypes.DEPTH)

    def channel_pause(self, channels):
        if self._hs_socket:
            self._hs_socket.channel_pause_resume(list(channels), Response.CHANNEL_PAUSE)

    def channel_resume(self, channels):
        if self._hs_socket:
            self._hs_socket.channel_pause_resume(list(channels), Response.CHANNEL_RESUME)

    def channel_mode(self, mode, channels):
        if self._hs_socket:
            self._hs_socket.channel_mode(list(channels), mode)

    def channel_unsubscribe(self, channels):
        if self._hs_socket:
            self._hs_socket.channel_unsubscribe(list(channels))

    def snapshot_scrip(self, scrips):
        if self._hs_socket:
            self._hs_socket.snapshot(list(scrips), FeedTypes.SCRIP)

    def snapshot_index(self, scrips):
        if self._hs_socket:
            self._hs_socket.snapshot(list(scrips), FeedTypes.INDEX)

    def snapshot_depth(self, scrips):
        if self._hs_socket:
            self._hs_socket.snapshot(list(scrips), FeedTypes.DEPTH)

    def subscribe_op_chain(self, scrip, strike_price, higher_strikes, lower_strikes, channel):
        if self._hs_socket:
            self._hs_socket.subscribe_op_chain(scrip, strike_price, higher_strikes, lower_strikes, channel)

    def add_scrip_to_batch(self, scrips, channels):
        if self._hs_socket:
            self._hs_socket.add_batch(list(scrips), list(channels), FeedTypes.SCRIP)

    def add_index_to_batch(self, scrips, channels):
        if self._hs_socket:
            self._hs_socket.add_batch(list(scrips), list(channels), FeedTypes.INDEX)

    def add_depth_to_batch(self, scrips, channels):
        if self._hs_socket:
            self._hs_socket.add_batch(list(scrips), list(channels), FeedTypes.DEPTH)

    def clear_batch(self):
        if self._hs_socket:
            self._hs_socket.clear_batch()

    def batch_subscribe(self):
        if self._hs_socket:
            self._hs_socket.batch_subs_or_unsubs(Response_20.BATCH_SUBSCRIPTION)

    def batch_unsubscribe(self):
        if self._hs_socket:
            self._hs_socket.batch_subs_or_unsubs(Response_20.BATCH_UNSUBSCRIPTION)
