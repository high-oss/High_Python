import time
import math
import threading
from abc import ABC, abstractmethod
from .hsenums import Response, ResponseStatus, RequestAckStatus, ServerTypes, RESPONSE_TABLE
from .mxjvgtns import GLmjYsli
from .clhcithd import NZRUsy4U
from .hslog import HSLog

class Tf3yoPr2(ABC):
    def __init__(self, feed_listener, hs_socket, hs_request, ping_interval, ack_count, server_types):
        self.counter = 0
        self.topic_list = [None] * 32768
        self.feed_listener = feed_listener
        self.hs_socket = hs_socket
        self.hs_request = hs_request
        self.ping_interval = ping_interval # as a number in seconds
        self.ack_count = ack_count
        self.server_types = server_types
        self.mapping = GLmjYsli()
        self.ping_interval_ms = ping_interval * 1000
        self.hs_request.set_hs_parser_instance(self)
        self.last_update_time = int(time.time() * 1000)
        self._oazcOvoh = None

    def load_dynamic_mapping(self, stream_json):
        pass

    def parse_data(self, topic_id, buffer):
        try:
            CFQAtcTO = Response.value_of(topic_id)
            BBcGzysQ = self.get_status(buffer)

            sNfNBfHX = RESPONSE_TABLE.get(CFQAtcTO)
            if sNfNBfHX:
                fBkRipSI = sNfNBfHX.get(BBcGzysQ)
                if fBkRipSI:
                    if fBkRipSI == ResponseStatus.optionChainSuccess:
                        buffer.move_forward(1) # fId
                        key = buffer.get_string(buffer.get_short())
                        buffer.move_forward(1) # fId
                        data = buffer.get_string(buffer.get_short())
                        scrip = self.hs_socket.opc_scrip_map.pop(key, None)
                        self.feed_listener.response(fBkRipSI.status_code, fBkRipSI.message, fBkRipSI.response_type, scrip, data)
                        return
                    self.feed_listener.response(fBkRipSI.status_code, fBkRipSI.message, fBkRipSI.response_type)
        except Exception as ex:
            HSLog.error(f"HSParser.parseData failed for topicId:{topic_id} : {ex}")

    def send_acknowledgement(self, buffer):
        if self.ack_count > 0:
            msg_num = buffer.get_int()
            HSLog.d3(f"msgNum:{msg_num}")
            try:
                self.counter += 1
                if self.counter == self.ack_count and self.hs_socket.ws_channel:
                    self.hs_socket.send_request_raw(self.hs_request.ack(msg_num))
                    HSLog.d3(f"Acknowledgement sent:{msg_num}")
                    self.counter = 0
            except Exception:
                pass

    def get_status(self, buffer):
        buffer.move_forward(4)
        return buffer.get() == RequestAckStatus.OK.int_val

    def send_request(self, request):
        # Returns True only when the request was actually handed to the socket.
        # Callers (e.g. the invalid-topic handler) rely on this to avoid tearing
        # down the connection before a diagnostic log has been sent.
        # (Dart hsparser.dart sendRequest:84-92)
        try:
            if request is None:
                return False
            self.hs_socket.send_request_raw(request)
            return True
        except Exception as ex:
            HSLog.warn(f"HSParser.sendRequest failed to send request : {ex}")
            return False

    def set_new_hs_socket(self, hs_socket):
        self.hs_socket = hs_socket

    def start_ping(self):
        if self.ping_interval > 0:
            if self._oazcOvoh:
                self._oazcOvoh.cancel()
            self._DCIwtTNC()

    def _DCIwtTNC(self):
        RquMtxba = int(time.time() * 1000)
        if (RquMtxba - self.last_update_time) > self.ping_interval_ms:
            try:
                if self.hs_socket.ws_channel:
                    self.hs_socket.send_request_raw(self.hs_request.ping)
                    HSLog.d3("Ping Sent")
            except Exception as ex:
                HSLog.warn(f"HSParser.startPing tick failed : {ex}")
        self._oazcOvoh = threading.Timer(self.ping_interval, self._DCIwtTNC)
        self._oazcOvoh.daemon = True
        self._oazcOvoh.start()

    @staticmethod
    def _QGmnOquz(x):
        # Mirror Dart's double.round().toInt(): nearest int, halves away from zero
        # (Python's built-in round() is banker's rounding, which differs on .5).
        return math.floor(x + 0.5) if x >= 0 else math.ceil(x - 0.5)

    def send_data(self, topic):
        PSeeeFBk = 0
        xTxqstNp = []
        xAWzgDVk = []
        for index, uRFDTJCA in enumerate(topic.update_flag_array):
            if uRFDTJCA:
                xTxqstNp.append(index)
                xAWzgDVk.append(topic.data_array[index])
                PSeeeFBk += 1

        if PSeeeFBk == 0:
            return

        if topic.feed_type == "sf":
            # Scrip logic — mirrors Dart hsParser.dart sendData exactly: every value
            # stays a RAW int (scaled by 10^precision); the consumer divides by the
            # precision. No stringification and no per-field pre-scaling of ap.
            try:
                if self.mapping.scrip_ltp_index in xTxqstNp or self.mapping.scrip_close_index in xTxqstNp:
                    CKstOhHz = topic.data_array[self.mapping.scrip_ltp_index]
                    close = topic.data_array[self.mapping.scrip_close_index]
                    if CKstOhHz != NZRUsy4U.TRASH_VALUE and close != NZRUsy4U.TRASH_VALUE and CKstOhHz != 0 and close != 0:
                        JBsJflNi = CKstOhHz - close
                        xTxqstNp.append(self.mapping.scrip_change_index)
                        xAWzgDVk.append(JBsJflNi)
                        kHqLHhnt = self._QGmnOquz((JBsJflNi / close) * topic.cal_value)
                        xTxqstNp.append(self.mapping.scrip_per_change_index)
                        xAWzgDVk.append(kHqLHhnt)

                if self.mapping.scrip_vol_index in xTxqstNp or self.mapping.scrip_ap_index in xTxqstNp:
                    KelPKcyE = topic.data_array[self.mapping.scrip_vol_index]
                    yHtCXDQh = topic.data_array[self.mapping.scrip_ap_index]
                    if KelPKcyE != NZRUsy4U.TRASH_VALUE and yHtCXDQh != NZRUsy4U.TRASH_VALUE and KelPKcyE != 0 and yHtCXDQh != 0:
                        IFyTMsMa = KelPKcyE * yHtCXDQh
                        xTxqstNp.append(self.mapping.scrip_to_index)
                        xAWzgDVk.append(IFyTMsMa)

                # oi_change / oi_change% derived exactly like change / perChange
                # above: oi plays the role of ltp, prev_oi the role of close (the
                # base/divisor). Gated on the fields being mapped (-1 when the
                # config omits them). (Dart hsParser.dart sendData:168-184)
                aFYDfgSm = getattr(self.mapping, 'scrip_oi_index', -1)
                IxRQIgpn = getattr(self.mapping, 'scrip_prev_oi_index', -1)
                LwYVYVns = getattr(self.mapping, 'scrip_oi_change_index', -1)
                Rmdqnphy = getattr(self.mapping, 'scrip_oi_change_pct_index', -1)
                if aFYDfgSm != -1 and IxRQIgpn != -1 and LwYVYVns != -1 and Rmdqnphy != -1 and (aFYDfgSm in xTxqstNp or IxRQIgpn in xTxqstNp):
                    PqHvgzNT = topic.data_array[aFYDfgSm]
                    iAoEOYLq = topic.data_array[IxRQIgpn]
                    if PqHvgzNT != NZRUsy4U.TRASH_VALUE and iAoEOYLq != NZRUsy4U.TRASH_VALUE and PqHvgzNT != 0 and iAoEOYLq != 0:
                        EzSPlarm = PqHvgzNT - iAoEOYLq
                        xTxqstNp.append(LwYVYVns)
                        xAWzgDVk.append(EzSPlarm)
                        LqUGlsbu = self._QGmnOquz((EzSPlarm / iAoEOYLq) * topic.cal_value)
                        xTxqstNp.append(Rmdqnphy)
                        xAWzgDVk.append(LqUGlsbu)
            except (ValueError, IndexError, ZeroDivisionError):
                pass

            self.feed_listener.scrip_data(topic.key, topic.ex_chg, topic.token, xTxqstNp, xAWzgDVk)

        elif topic.feed_type == "dp":
            self.feed_listener.depth_data(topic.key, topic.ex_chg, topic.token, xTxqstNp, xAWzgDVk)

        elif topic.feed_type == "if":
            try:
                if self.mapping.index_ltp_index in xTxqstNp or self.mapping.index_close_index in xTxqstNp:
                    CKstOhHz = topic.data_array[self.mapping.index_ltp_index]
                    close = topic.data_array[self.mapping.index_close_index]
                    if CKstOhHz != NZRUsy4U.TRASH_VALUE and close != NZRUsy4U.TRASH_VALUE and CKstOhHz != 0 and close != 0:
                        JBsJflNi = CKstOhHz - close
                        xTxqstNp.append(self.mapping.index_change_index)
                        xAWzgDVk.append(JBsJflNi)
                        kHqLHhnt = self._QGmnOquz((JBsJflNi / close) * topic.cal_value)
                        xTxqstNp.append(self.mapping.index_per_change_index)
                        xAWzgDVk.append(kHqLHhnt)
            except (ValueError, IndexError, ZeroDivisionError):
                pass
            self.feed_listener.index_data(topic.key, topic.ex_chg, topic.token, xTxqstNp, xAWzgDVk)

        for i in range(len(topic.update_flag_array)):
            topic.update_flag_array[i] = False
