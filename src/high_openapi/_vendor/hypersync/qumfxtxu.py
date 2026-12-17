import json
import re
import time
import websocket
import threading
from .elwkhlhr import XgCFpmtd
from .vzzqpbtz import IcL9Km5O
from .vnjrehfk import XD6f9VMk
from .hrvylsdv import HbUSLPdo
from .aswsxtdp import NgxfTXkd
from .pipdzzql import KDPZci1m
from .bjvpdipp import AnGBtBxi
from .hsenums import Response, Response_20, ResponseStatus, ResponseStatus_20, ServerTypes, ConnectionStatus, RequestAckStatus, UserTypes, SessionStatus, FeedTypes, ChannelModes
from .hslog import HSLog
from .wuwwsqdx import QL2l6FVg
from .zxfrtywc import WjsFRWPs
from .fqxuxuxv import R5mBhfz9

class SBI18YbR:
    # Static/shared live-connection guard, mirroring Dart's `static int _liveHash`.
    # When a connection is replaced, the old socket's on_close/on_error compare
    # their own channel id against this and bail out — so a replaced connection's
    # callbacks can never fire into the live one.
    _kZREiiVH = 0

    def __init__(self, url, feed_listener, ping_interval_in_secs, dirty_ref=None):
        self._lFRTXdio = url
        self._NBPMOgUP = feed_listener
        self._iIzRsFgR = ping_interval_in_secs
        self.ws_channel = None
        self._uxLWcpUG = False
        self._pCCiMabP = False
        self._JoPFGnnw = None
        self._umRgUDNW = None
        self._LIQanyFR = None
        self.opc_scrip_map = {}
        self.status = ConnectionStatus.DISCONNECTED
        self._JNTDjSBq = 100
        self._oUvneKmv = 500
        self._UGrXZLhR = {}
        self.send_invalid_topic_buffer = False
        self.invalid_topic_cooldown_in_ms = 900000  # 15 mins default
        self._OAPLCEAl = {}
        self._MfKwIJxq = False
        self._ZUdJgbzN = ServerTypes.V10

        if dirty_ref:
            self._LIQanyFR = dirty_ref._LIQanyFR
            self._JoPFGnnw = dirty_ref._JoPFGnnw
            self._umRgUDNW = dirty_ref._umRgUDNW
            self._OAPLCEAl = dirty_ref._OAPLCEAl
            # Preserve the detected server version across reconnect — otherwise the
            # new socket defaults to v1.0 and the RECONNECTION_GBL JOIN handler
            # doesn't reset it, so v2.0 data is mis-parsed via the legacy framing.
            self._ZUdJgbzN = dirty_ref._ZUdJgbzN

    def connect(self, is_multi_token, token, redis_key, user_type, device_id, src, is_reconnection):
        try:
            HSLog.info("HSSocket.connect url=%s isReconnection=%s multiToken=%s" % (self._lFRTXdio, is_reconnection, is_multi_token))
            req = None
            if is_reconnection and isinstance(self._JoPFGnnw, R5mBhfz9) and isinstance(self._umRgUDNW, NgxfTXkd) and self._LIQanyFR:
                req = self._umRgUDNW.reconnection(
                    token,
                    user_type,
                    self._LIQanyFR.session_id(),
                    self._LIQanyFR.req_id(),
                    self._LIQanyFR.ack_count()
                )
            else:
                if is_multi_token:
                    req = XD6f9VMk().auth_jwt(token, redis_key, user_type, device_id=device_id or KDPZci1m.SRC)
                else:
                    # Concatenation, NOT an f-string: the obfuscator does not rename identifiers
                    # inside f-string interpolations, so `f"{HSRequestUtil.SRC}-..."` would keep the
                    # un-renamed class name and raise NameError in the obfuscated build. As plain
                    # Name references, HSRequestUtil is renamed consistently. Output is identical.
                    source = (KDPZci1m.SRC + "-" + src) if src else KDPZci1m.SRC
                    req = XD6f9VMk().auth_x_access_token(token, user_type, device_id=device_id or KDPZci1m.SRC, source=source)

            def on_message(ws, message):
                self._RJCshFdM(message)

            def on_error(ws, error):
                # Stale-guard: ignore errors from a connection that has been replaced.
                if id(ws) == SBI18YbR._kZREiiVH and self._NBPMOgUP:
                    HSLog.error("HSSocket on_error: %s" % error)
                    self._NBPMOgUP.response(
                        ResponseStatus.connInternalError.status_code,
                        ResponseStatus.connInternalError.message,
                        ResponseStatus.connInternalError.response_type,
                        error
                    )

            def on_close(ws, close_status_code, close_msg):
                self._OWvkhcGy(ws, close_status_code)

            def on_open(ws):
                try:
                    HSLog.d3("HSSocket ws open — sending auth/reconn request")
                    self.status = ConnectionStatus.AUTH_IN_PROGRESS
                    ws.send(req, opcode=websocket.ABNF.OPCODE_BINARY)
                except Exception as ex:
                    HSLog.error("HSSocket.connect ready-handler failed: %s" % ex)
                    if id(ws) == SBI18YbR._kZREiiVH and self._NBPMOgUP:
                        self._NBPMOgUP.response(
                            ResponseStatus.connCreationError.status_code,
                            ResponseStatus.connCreationError.message,
                            ResponseStatus.connCreationError.response_type,
                            ex
                        )

            self.ws_channel = websocket.WebSocketApp(self._lFRTXdio,
                                                    on_open=on_open,
                                                    on_message=on_message,
                                                    on_error=on_error,
                                                    on_close=on_close)
            SBI18YbR._kZREiiVH = id(self.ws_channel)

            wst = threading.Thread(target=self.ws_channel.run_forever)
            wst.daemon = True
            wst.start()
        except Exception as ex:
            HSLog.error("HSSocket.connect failed: %s" % ex)
            if self._NBPMOgUP:
                self._NBPMOgUP.response(
                    ResponseStatus.connCreationError.status_code,
                    ResponseStatus.connCreationError.message,
                    ResponseStatus.connCreationError.response_type,
                    ex
                )

    def _RJCshFdM(self, data):
        try:
            if not isinstance(data, (bytes, bytearray)):
                return
            buffer = AnGBtBxi.wrap(data)
            if not self._MfKwIJxq or (self._MfKwIJxq and self._ZUdJgbzN != ServerTypes.V20):
                buffer.move_forward(2)  # packetLen
                lhFHKDeA = buffer.get()
                oOdiMiwU = Response.value_of(lhFHKDeA)

                if oOdiMiwU == Response.CONNECTION_GBL:
                    jvZNkcFU = buffer.get()
                    buffer.move_forward(3)
                    if buffer.get() == RequestAckStatus.OK.int_val:
                        self.status = ConnectionStatus.CONNECTED
                        self._MfKwIJxq = True
                        if jvZNkcFU >= 2:
                            buffer.move_forward(1)  # fId
                            gqKRdIgg = buffer.get_short()
                            WlhfifQi = buffer.get_int() if gqKRdIgg == 4 else (buffer.get_short() if gqKRdIgg == 2 else buffer.get())

                            if jvZNkcFU >= 3:
                                buffer.move_forward(1)  # fId
                                vKjrFzez = buffer.get_string(buffer.get_short())
                                YWzITcPd = json.loads(vKjrFzez)
                                YuMUOOhW = int(YWzITcPd['protocol'].split(".")[0])

                                if jvZNkcFU >= 5:
                                    buffer.get()  # fId
                                    buffer.get_short()  # valLen
                                    self._oUvneKmv = buffer.get_int()

                                    buffer.get()  # fId
                                    buffer.get_short()  # valLen
                                    self._JNTDjSBq = buffer.get_int()

                                    if jvZNkcFU >= 7:
                                        buffer.get()  # fId
                                        buffer.get_short()  # valLen
                                        self.send_invalid_topic_buffer = buffer.get() == 1

                                        buffer.get()  # fId
                                        buffer.get_short()  # valLen
                                        self.invalid_topic_cooldown_in_ms = buffer.get_int() * 60000

                                if YuMUOOhW >= 2:
                                    self._ZUdJgbzN = ServerTypes.V20
                                    VMrSmDHY = YWzITcPd["constTmSec"]
                                    self._umRgUDNW = self._FOiEgZdR(NgxfTXkd)
                                    self._JoPFGnnw = self._pIjvJvSk(R5mBhfz9, self._umRgUDNW, self._NBPMOgUP, self._iIzRsFgR, WlhfifQi, server_base_time=VMrSmDHY, pending_ack_response_map=self._OAPLCEAl)
                                else:
                                    self._ZUdJgbzN = ServerTypes.V15
                                    self._umRgUDNW = self._FOiEgZdR(HbUSLPdo)
                                    self._JoPFGnnw = self._pIjvJvSk(WjsFRWPs, self._umRgUDNW, self._NBPMOgUP, self._iIzRsFgR, WlhfifQi)
                                self._JoPFGnnw.load_dynamic_mapping(YWzITcPd)
                            else:
                                self._umRgUDNW = self._FOiEgZdR(XD6f9VMk)
                                self._JoPFGnnw = self._pIjvJvSk(QL2l6FVg, self._umRgUDNW, self._NBPMOgUP, self._iIzRsFgR, WlhfifQi)

                            self._JoPFGnnw.last_update_time = int(time.time() * 1000)
                            self._JoPFGnnw.start_ping()
                            HSLog.info("HSSocket connected, server=%s ackCount=%d" % (self._JoPFGnnw.server_types.val, WlhfifQi))
                            if self._NBPMOgUP:
                                wGzLscPQ = ResponseStatus.connSuccess.message
                                if jvZNkcFU >= 5:
                                    wGzLscPQ = "%s , maxScripsPerReq : %d, maxScripsPerConn : %d" % (wGzLscPQ, self._JNTDjSBq, self._oUvneKmv)
                                self._NBPMOgUP.response(ResponseStatus.connSuccess.status_code, wGzLscPQ, ResponseStatus.connSuccess.response_type, self._JoPFGnnw.server_types.val)

                            if not self._LIQanyFR or not isinstance(self._JoPFGnnw, R5mBhfz9):
                                self._LIQanyFR = XgCFpmtd()

                            self._LIQanyFR.ack_count(WlhfifQi)
                            self._umRgUDNW.hs_auth_data_model = self._LIQanyFR
                        else:
                            HSLog.error("HSSocket: AckCount is unavailable")
                            self.ws_channel.close()
                            self._cCOUeKea()
                    else:
                        self._cCOUeKea()
                elif oOdiMiwU == Response.RECONNECTION_GBL:
                    # LE short in dart
                    vdbrxisH = buffer.get_short_le()
                    if buffer.get() == RequestAckStatus.OK.int_val:
                        lpTTFRyk = SessionStatus.value_of(buffer.get())
                        yrYXWGHB = buffer.get_short()
                        aTCjmcql = buffer.get_int()
                        if not self._LIQanyFR or lpTTFRyk == SessionStatus.NEW:
                            self._LIQanyFR = XgCFpmtd()
                        self._LIQanyFR.session_status(lpTTFRyk)
                        self._LIQanyFR.session_id(aTCjmcql)
                        self._LIQanyFR.req_id(yrYXWGHB)
                        if lpTTFRyk == SessionStatus.JOIN:
                            HSLog.info("HSSocket reconnected (JOIN), server=%s" % self._ZUdJgbzN.val)
                            if self._NBPMOgUP:
                                self._NBPMOgUP.response(ResponseStatus.reConnSuccess.status_code, ResponseStatus.reConnSuccess.message, ResponseStatus.reConnSuccess.response_type)
                            # Parity with the CONNECTION_GBL handler — JOIN means the
                            # session is live again, so flip status to CONNECTED.
                            self.status = ConnectionStatus.CONNECTED
                            self._MfKwIJxq = True
                            if self._JoPFGnnw and self.ws_channel:
                                self._JoPFGnnw.set_new_hs_socket(self)
                                self._JoPFGnnw.start_ping()
                elif oOdiMiwU == Response.CLIENT_MSG:
                    msg = buffer.get_string(buffer.get())
                    if self._NBPMOgUP:
                        self._NBPMOgUP.response(ResponseStatus.clientMsgData.status_code, ResponseStatus.clientMsgData.message, ResponseStatus.clientMsgData.response_type, "infoMsg", msg)
                elif self._JoPFGnnw:
                    self._JoPFGnnw.last_update_time = int(time.time() * 1000)
                    self._JoPFGnnw.parse_data(lhFHKDeA, buffer)
                else:
                    HSLog.warn("HSSocket: parser not available, type=%s" % oOdiMiwU)
            else:
                # v2.0 logic
                KdbLLzjJ = buffer.get_short()
                for i in range(KdbLLzjJ):
                    try:
                        topic_id = buffer.get()
                        if topic_id > 127:
                            topic_id = ((topic_id & 0xFF) << 8) | (buffer.get() & 0xFF)
                            if topic_id >= 0x8000:
                                topic_id -= 0x10000

                        response = Response_20.value_of(topic_id)
                        if response == Response_20.CLIENT_MSG:
                            msg = buffer.get_string(buffer.get())
                            if self._NBPMOgUP:
                                self._NBPMOgUP.response(ResponseStatus.clientMsgData.status_code, ResponseStatus.clientMsgData.message, ResponseStatus.clientMsgData.response_type, "infoMsg", msg)
                        else:
                            self._JoPFGnnw.last_update_time = int(time.time() * 1000)
                            self._JoPFGnnw.parse_data(topic_id, buffer)
                    except Exception as ex:
                        # A bad scrip leaves the buffer position untrustworthy — the wire
                        # is desynced, so log and disconnect to force a clean resync rather
                        # than parse the rest of this (now meaningless) frame.
                        HSLog.error("HSSocket._on_data failed parsing scrip #%d of frame — disconnecting to resync: %s" % (i, ex))
                        self.disconnect(False)
                        break
        except Exception as ex:
            # Last-resort guard so a malformed packet can never kill the websocket
            # stream (and thus the whole SDK).
            HSLog.error("HSSocket._on_data failed to handle incoming data: %s" % ex)
            # HSM 2.0: an unhandled failure here means the wire is desynced —
            # disconnect to resync. v1.x paths are left untouched.
            if self._MfKwIJxq and self._ZUdJgbzN == ServerTypes.V20:
                self.disconnect(False)

    def disconnect(self, is_user_call=False):
        try:
            HSLog.info("HSSocket.disconnect isUserCall=%s" % is_user_call)
            self.status = ConnectionStatus.DISCONNECTED
            self._SouFRXTZ(is_user_call)
            self._uxLWcpUG = is_user_call
            self._pCCiMabP = not is_user_call
            if self.ws_channel:
                self.ws_channel.close()
        except Exception as ex:
            HSLog.warn("HSSocket.disconnect failed: %s" % ex)

    def _SouFRXTZ(self, is_user_call):
        if not is_user_call:
            self._NBPMOgUP = None

    def _OWvkhcGy(self, ws, close_status_code=None):
        self.status = ConnectionStatus.DISCONNECTED

        # Stale-guard: a replaced connection's on_close must not fire into the live one.
        if id(self.ws_channel) != SBI18YbR._kZREiiVH:
            return

        HSLog.d3("HSSocket._on_close closeCode=%s isReConn=%s isUserCall=%s" % (close_status_code, self._pCCiMabP, self._uxLWcpUG))

        if self._pCCiMabP:
            self._pCCiMabP = False
            self.ws_channel = None
        elif self._uxLWcpUG:
            if self._NBPMOgUP:
                self._NBPMOgUP.response(ResponseStatus.connClosedSuccess.status_code, ResponseStatus.connClosedSuccess.message, ResponseStatus.connClosedSuccess.response_type)
            self._uxLWcpUG = False
            self._MfKwIJxq = False
            self.ws_channel = None
        elif self.ws_channel:
            if close_status_code is None:
                if self._NBPMOgUP:
                    self._NBPMOgUP.response(ResponseStatus.connUnableToConnect.status_code, ResponseStatus.connUnableToConnect.message, ResponseStatus.connUnableToConnect.response_type)
            else:
                if close_status_code == 1000:
                    if self._NBPMOgUP:
                        self._NBPMOgUP.response(ResponseStatus.connClosedSuccess.status_code, ResponseStatus.connClosedSuccess.message, ResponseStatus.connClosedSuccess.response_type)
                else:
                    if self._NBPMOgUP:
                        self._NBPMOgUP.response(ResponseStatus.connClosedAbnormally.status_code, ResponseStatus.connClosedAbnormally.message, ResponseStatus.connClosedAbnormally.response_type)
                self.ws_channel = None

    def _bmkJgOfw(self, where, ex):
        # Notifies the caller (and logs) when a request could not be built/sent,
        # so an exception while preparing a request never crashes the SDK.
        HSLog.error("HSSocket.%s failed: %s" % (where, ex))
        if self._NBPMOgUP:
            self._NBPMOgUP.response(ResponseStatus.connNotAvailableForReq.status_code, ResponseStatus.connNotAvailableForReq.message, ResponseStatus.connNotAvailableForReq.response_type)

    def subscribe(self, scrips, channel, feed_type):
        try:
            TfaGDuTL = Response_20.SUBSCRIPTION if self._ZUdJgbzN == ServerTypes.V20 else Response.SUBSCRIPTION
            if self._upzdDpnW(TfaGDuTL, scrips, feed_type.val, channel, False):
                cwRZNrpp = self._umRgUDNW.subs_or_unsubs(scrips, TfaGDuTL, feed_type, channel)
                self.send_request_raw(cwRZNrpp)
        except Exception as ex:
            self._bmkJgOfw('subscribe', ex)

    def unsubscribe(self, scrips, channel, feed_type):
        try:
            SqisKgIN = Response_20.UNSUBSCRIPTION if self._ZUdJgbzN == ServerTypes.V20 else Response.UNSUBSCRIPTION
            if self._upzdDpnW(SqisKgIN, scrips, feed_type.val, channel, True):
                vTlDQKuw = self._umRgUDNW.subs_or_unsubs(scrips, SqisKgIN, feed_type, channel)
                self.send_request_raw(vTlDQKuw)
        except Exception as ex:
            self._bmkJgOfw('unsubscribe', ex)

    def channel_pause_resume(self, channel_array, res_type):
        try:
            if self._ZUdJgbzN == ServerTypes.V20:
                hkbRhZHW = Response_20.CHANNEL_PAUSE if res_type == Response.CHANNEL_PAUSE else Response_20.CHANNEL_RESUME
            else:
                hkbRhZHW = res_type
            EaeVPwrY = self._umRgUDNW.channel_pause_resume(channel_array, hkbRhZHW)
            self.send_request_raw(EaeVPwrY)
        except Exception as ex:
            self._bmkJgOfw('channel_pause_resume', ex)

    def channel_mode(self, channel_array, channel_mode):
        try:
            if self._kIsamWyu(R5mBhfz9) or self._kIsamWyu(WjsFRWPs):
                rXRcNddR = Response_20.CHANNEL_MODE if self._ZUdJgbzN == ServerTypes.V20 else Response.CHANNEL_MODE
                hRxkjOmi = self._umRgUDNW.channel_mode(rXRcNddR, channel_mode, channel_array)
                self.send_request_raw(hRxkjOmi)
        except Exception as ex:
            self._bmkJgOfw('channel_mode', ex)

    def channel_unsubscribe(self, channel_array):
        try:
            if self._kIsamWyu(R5mBhfz9):
                wBYuupXz = self._umRgUDNW.channel_unsubscribe(Response_20.CHANNEL_UNSUBSCRIPTION, channel_array)
                self.send_request_raw(wBYuupXz)
        except Exception as ex:
            self._bmkJgOfw('channel_unsubscribe', ex)

    def snapshot(self, scrips, feed_type):
        try:
            if self._PnzzHgbX(scrips, Response.SNAPSHOT):
                PYWrSGSR = self._umRgUDNW.snapshot(Response.SNAPSHOT, scrips, feed_type)
                self.send_request_raw(PYWrSGSR)
        except Exception as ex:
            self._bmkJgOfw('snapshot', ex)

    def subscribe_op_chain(self, scrip, strike_price, higher_strikes, lower_strikes, channel):
        try:
            if not re.match(r"(^(0[1-9]|[12][0-9]|3[01])/(0[1-9]|1[012])/20\d{2})$", scrip.exp_date):
                if self._NBPMOgUP:
                    self._NBPMOgUP.response(ResponseStatus.invalidDateFormat.status_code, ResponseStatus.invalidDateFormat.message, ResponseStatus.invalidDateFormat.response_type)
                return
            XGCwEtEb = self._umRgUDNW.op_chain(scrip, strike_price, higher_strikes, lower_strikes, channel)
            self.send_request_raw(XGCwEtEb)
            self.opc_scrip_map[scrip.get_key()] = scrip
        except Exception as ex:
            self._bmkJgOfw('subscribe_op_chain', ex)

    def clear_batch(self):
        try:
            if self._kIsamWyu(R5mBhfz9):
                self._umRgUDNW.batch_map.clear()
                if self._NBPMOgUP:
                    self._NBPMOgUP.response(ResponseStatus_20.batchClearSuccessMsg.status_code, ResponseStatus_20.batchClearSuccessMsg.message, ResponseStatus_20.batchClearSuccessMsg.response_type)
        except Exception as ex:
            self._bmkJgOfw('clear_batch', ex)

    def batch_subs_or_unsubs(self, req_type):
        try:
            if self._kIsamWyu(R5mBhfz9):
                JhrTKgzm = self._umRgUDNW.batch_subs_or_unsubs(req_type)
                self.send_request_raw(JhrTKgzm)
        except Exception as ex:
            self._bmkJgOfw('batch_subs_or_unsubs', ex)

    def add_batch(self, scrips, channels, feed_type):
        try:
            if self._kIsamWyu(R5mBhfz9):
                UjQQimeT = self._umRgUDNW
                for scrip in scrips:
                    tBBMfuVM = f"{feed_type.val}|{scrip}"
                    if tBBMfuVM not in UjQQimeT.batch_map:
                        UjQQimeT.batch_map[tBBMfuVM] = []
                    UjQQimeT.batch_map[tBBMfuVM].extend(channels)
                    # Dedupe while PRESERVING insertion order (mirrors Dart's
                    # LinkedHashSet toSet().toList()); `set()` would shuffle order.
                    UjQQimeT.batch_map[tBBMfuVM] = list(dict.fromkeys(UjQQimeT.batch_map[tBBMfuVM]))
        except Exception as ex:
            self._bmkJgOfw('add_batch', ex)

    def _luEfcnGJ(self, scrips_array, channel_num, is_unsubscribe):
        if is_unsubscribe:
            for scrip in scrips_array:
                channels = self._UGrXZLhR.get(scrip)
                if channels is None:
                    continue
                fVekSoUi = [hEsToTYt for hEsToTYt in channels if hEsToTYt != channel_num]
                if not fVekSoUi:
                    self._UGrXZLhR.pop(scrip, None)
                else:
                    self._UGrXZLhR[scrip] = fVekSoUi
        else:
            for scrip in scrips_array:
                channels = self._UGrXZLhR.get(scrip)
                if channels is None:
                    self._UGrXZLhR[scrip] = [channel_num]
                elif channel_num not in channels:
                    channels.append(channel_num)

    def _upzdDpnW(self, response_type, scrips, scrip_type, channel_num, is_unsubscribe):
        if not scrips:
            return False

        if len(scrips) > self._JNTDjSBq:
            if self._NBPMOgUP:
                self._NBPMOgUP.response(ResponseStatus.maxReqScripError.status_code,
                                             "%s Limit : %d" % (ResponseStatus.maxReqScripError.message, self._JNTDjSBq),
                                             response_type)
            return False

        kOVgEKGR = ["%s%s" % (scrip_type, scrip) for scrip in scrips]

        if is_unsubscribe:
            self._luEfcnGJ(kOVgEKGR, channel_num, is_unsubscribe)
            return True

        MuyeBqFa = len([zgUUlLkb for zgUUlLkb in kOVgEKGR if zgUUlLkb not in self._UGrXZLhR])
        if len(self._UGrXZLhR) + MuyeBqFa > self._oUvneKmv:
            if self._NBPMOgUP:
                self._NBPMOgUP.response(ResponseStatus.maxConnScripError.status_code,
                                             "%s Limit : %d, Scrips subscribed: %d" % (ResponseStatus.maxConnScripError.message, self._oUvneKmv, len(self._UGrXZLhR)),
                                             response_type)
            return False

        self._luEfcnGJ(kOVgEKGR, channel_num, is_unsubscribe)
        return True

    def _PnzzHgbX(self, scrips, response_type):
        if len(scrips) > self._JNTDjSBq:
            if self._NBPMOgUP:
                self._NBPMOgUP.response(ResponseStatus.maxReqScripError.status_code,
                                             "%s Limit : %d" % (ResponseStatus.maxReqScripError.message, self._JNTDjSBq),
                                             response_type)
            return False
        return True

    def _kIsamWyu(self, parser_cls):
        if isinstance(self._JoPFGnnw, parser_cls):
            return True
        if self._NBPMOgUP:
            self._NBPMOgUP.response(ResponseStatus.requestNotSupported.status_code, ResponseStatus.requestNotSupported.message, ResponseStatus.requestNotSupported.response_type)
        return False

    def send_request_raw(self, request):
        if not self._uxLWcpUG and self.ws_channel and request:
            try:
                self.ws_channel.send(request, opcode=websocket.ABNF.OPCODE_BINARY)
                if isinstance(self._umRgUDNW, NgxfTXkd):
                    # reqId is at request[3] and [4]
                    LfStAkCL = ((request[3] & 0xff) << 8) | (request[4] & 0xff)
                    self._OAPLCEAl[LfStAkCL] = request
            except Exception as ex:
                HSLog.error("HSSocket.send_request_raw failed to send: %s" % ex)
                if self._NBPMOgUP:
                    self._NBPMOgUP.response(ResponseStatus.connNotAvailableForReq.status_code, ResponseStatus.connNotAvailableForReq.message, ResponseStatus.connNotAvailableForReq.response_type)
        else:
            if self._NBPMOgUP:
                self._NBPMOgUP.response(ResponseStatus.connNotAvailableForReq.status_code, ResponseStatus.connNotAvailableForReq.message, ResponseStatus.connNotAvailableForReq.response_type)

    def _cCOUeKea(self):
        if self._NBPMOgUP:
            self._NBPMOgUP.response(ResponseStatus.connFailed.status_code, ResponseStatus.connFailed.message, ResponseStatus.connFailed.response_type)
        self.disconnect()

    def _pIjvJvSk(self, parser_type, hs_request, feed_listener, ping_interval, ack_count, server_base_time=0, pending_ack_response_map=None):
        if parser_type == R5mBhfz9:
            SRiLqxMp = R5mBhfz9(feed_listener, self, hs_request, ping_interval, ack_count, server_base_time, pending_ack_response_map)
            self._OAPLCEAl = {}
            return SRiLqxMp
        elif parser_type == WjsFRWPs:
            return WjsFRWPs(feed_listener, self, hs_request, ping_interval, ack_count)
        else:
            return QL2l6FVg(feed_listener, self, hs_request, ping_interval, ack_count)

    def _FOiEgZdR(self, request_type):
        if request_type == NgxfTXkd:
            return NgxfTXkd()
        elif request_type == HbUSLPdo:
            return HbUSLPdo()
        else:
            return XD6f9VMk()
