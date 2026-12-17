from .hrvylsdv import HbUSLPdo
from .pipdzzql import KDPZci1m
from .bjvpdipp import AnGBtBxi
from .hsenums import Response, Response_20
from .hslog import HSLog


class NgxfTXkd(HbUSLPdo):
    def __init__(self):
        super().__init__()
        self.topic_name_list = []
        self.batch_map = {}
        self.ping = bytes([0, 1, 129, 1])  # -127 in signed 8-bit is 129 in unsigned

    def ack(self, msg_num):
        buffer = AnGBtBxi.allocate(12, True)
        buffer.add_short(Response_20.ACK.int_val)
        buffer.add_byte(1)
        self._xHnHJKuD(buffer, 1, msg_num)
        return buffer.get_bytes()

    def subs_or_unsubs(self, scrips, req_type, feed_type, channel):
        fcJGtNvr = self._liaggWbq(scrips, feed_type, req_type == Response_20.SUBSCRIPTION)
        buffer = AnGBtBxi.allocate(22 + len(fcJGtNvr), True)
        HSLog.d3("SubsReq::reqType intVal = " + str(req_type.int_val))
        buffer.add_short(req_type.int_val)
        buffer.add_short(self.hs_auth_data_model.increment_and_get_req_id())
        buffer.add_long(0)
        buffer.add_byte(2)
        self._CKgrkdEE(buffer, 1, fcJGtNvr)
        self._tYkuiSqG(buffer, 2, channel)
        return buffer.get_bytes()

    def _liaggWbq(self, scrips, feed_type, is_subscribe=True):
        KLMitVWd = []
        DLEVCtSY = 0
        ngZrsmOx = 3 if is_subscribe else 1
        prefix = feed_type.val
        for scrip in scrips:
            ocAixzMr = f"{prefix}|{scrip}"
            KLMitVWd.append(ocAixzMr)
            DLEVCtSY += len(ocAixzMr) + ngZrsmOx

        voFLOlMf = len(KLMitVWd)
        DDPyoJgj = bytearray(DLEVCtSY + 2)
        JFjeFghf = 0
        DDPyoJgj[JFjeFghf] = (voFLOlMf >> 8) & 0xFF
        DDPyoJgj[JFjeFghf+1] = voFLOlMf & 0xFF
        JFjeFghf += 2

        for scrip in KLMitVWd:
            if is_subscribe:
                topic_id = self._enJNNMft(scrip)
                HSLog.d3("SubsReq::topicId for " + scrip + ": " + str(topic_id))
                DDPyoJgj[JFjeFghf] = (topic_id >> 8) & 0xFF
                DDPyoJgj[JFjeFghf+1] = topic_id & 0xFF
                JFjeFghf += 2

            fHZFpBJl = scrip.encode('utf-8')
            DDPyoJgj[JFjeFghf] = len(fHZFpBJl) & 0xFF
            JFjeFghf += 1
            DDPyoJgj[JFjeFghf:JFjeFghf+len(fHZFpBJl)] = fHZFpBJl
            JFjeFghf += len(fHZFpBJl)
        return DDPyoJgj

    def _enJNNMft(self, scrip):
        if scrip not in self.topic_name_list:
            topic_id = len(self.topic_name_list)
            self.topic_name_list.append(scrip)
            from .clhcithd import NZRUsy4U
            self.hs_parser.topic_list[topic_id] = NZRUsy4U.create_new_topic(topic_id, scrip, self.hs_parser.mapping)
            return topic_id
        return self.topic_name_list.index(scrip)

    def channel_unsubscribe(self, req_type, channels):
        buffer = AnGBtBxi.allocate(26, True)
        buffer.add_short(req_type.int_val)
        buffer.add_short(self.hs_auth_data_model.increment_and_get_req_id())
        buffer.add_long(0)
        buffer.add_byte(1)
        bIPacJgU = 0
        for channel in channels:
            if 0 < channel < 64:
                bIPacJgU |= (1 << channel)
        self._QRIULZvw(buffer, 1, bIPacJgU)
        return buffer.get_bytes()

    def reconnection(self, x_access_token, user_type, session_id, last_req_id, ack_count, source=KDPZci1m.SRC, device_id=KDPZci1m.SRC):
        buffer = AnGBtBxi.allocate(58 + len(x_access_token) + len(device_id) + len(source), True)
        buffer.add_byte(Response.RECONNECTION_GBL.int_val)
        buffer.add_byte(9)
        self._JjzDftHc(buffer, 1, x_access_token)
        self._tYkuiSqG(buffer, 2, user_type.int_val)
        self._tYkuiSqG(buffer, 3, 1)
        self._JjzDftHc(buffer, 4, source)
        self._JjzDftHc(buffer, 5, device_id)
        self._DlARjfqQ(buffer, 6)
        self._xHnHJKuD(buffer, 7, session_id)
        self._ZHlEQGRf(buffer, 8, last_req_id)
        self._xHnHJKuD(buffer, 9, ack_count)
        return buffer.get_bytes()

    def batch_subs_or_unsubs(self, req_type):
        if not self.batch_map:
            return None
        rktJZHea = self._bntMdEUf(req_type == Response_20.BATCH_SUBSCRIPTION)
        buffer = AnGBtBxi.allocate(len(rktJZHea) + 18, True)
        buffer.add_short(req_type.int_val)
        buffer.add_short(self.hs_auth_data_model.increment_and_get_req_id())
        buffer.add_long(0)
        buffer.add_byte(1)
        self._CKgrkdEE(buffer, 1, rktJZHea)
        self.batch_map.clear()
        return buffer.get_bytes()

    def _bntMdEUf(self, is_subscribe):
        nAsQWNEq = 4 if is_subscribe else 2
        ervGOrnC = len(self.batch_map)
        cZsLeVKy = 0
        for scrip, channels in self.batch_map.items():
            cZsLeVKy += len(scrip) + nAsQWNEq + len(channels)

        DNLLsVEN = bytearray(cZsLeVKy + 2)
        cfqeLVJD = 0
        DNLLsVEN[cfqeLVJD] = (ervGOrnC >> 8) & 0xFF
        DNLLsVEN[cfqeLVJD+1] = ervGOrnC & 0xFF
        cfqeLVJD += 2

        for scrip, channels in self.batch_map.items():
            if is_subscribe:
                topic_id = self._enJNNMft(scrip)
                HSLog.d3("SubsReq::topicId for " + scrip + ": " + str(topic_id))
                DNLLsVEN[cfqeLVJD] = (topic_id >> 8) & 0xFF
                DNLLsVEN[cfqeLVJD+1] = topic_id & 0xFF
                cfqeLVJD += 2

            yUjcmTMp = scrip.encode('utf-8')
            DNLLsVEN[cfqeLVJD] = len(yUjcmTMp) & 0xFF
            cfqeLVJD += 1
            DNLLsVEN[cfqeLVJD:cfqeLVJD+len(yUjcmTMp)] = yUjcmTMp
            cfqeLVJD += len(yUjcmTMp)

            DNLLsVEN[cfqeLVJD] = len(channels) & 0xFF
            cfqeLVJD += 1
            for cBVPcacF in channels:
                DNLLsVEN[cfqeLVJD] = cBVPcacF & 0xFF
                cfqeLVJD += 1
        return DNLLsVEN

    def channel_pause_resume(self, channels, req_type):
        buffer = AnGBtBxi.allocate(26, True)
        buffer.add_short(req_type.int_val)
        buffer.add_short(self.hs_auth_data_model.increment_and_get_req_id())
        buffer.add_long(0)
        buffer.add_byte(1)
        YmdGhheo = 0
        for channel in channels:
            if 0 < channel < 64:
                YmdGhheo |= (1 << channel)
        self._QRIULZvw(buffer, 1, YmdGhheo)
        return buffer.get_bytes()

    def channel_mode(self, req_type, channel_mode, channels):
        buffer = AnGBtBxi.allocate(30, True)
        buffer.add_short(req_type.int_val)
        buffer.add_short(self.hs_auth_data_model.increment_and_get_req_id())
        buffer.add_long(0)
        buffer.add_byte(2)
        qdIyXydc = 0
        for channel in channels:
            if 0 < channel < 64:
                qdIyXydc |= (1 << channel)
        self._QRIULZvw(buffer, 1, qdIyXydc)
        self._tYkuiSqG(buffer, 2, channel_mode.int_val)
        return buffer.get_bytes()

    def log(self, msg, data_buffer=None, topic_map=None):
        if data_buffer is not None and topic_map is not None:
            # 3 fields: message, raw buffer bytes, client topic map
            buffer = AnGBtBxi.allocate(14 + len(msg) + len(data_buffer) + len(topic_map), True)
            buffer.add_short(Response_20.LOG.int_val)
            buffer.add_byte(3)
            self._JjzDftHc(buffer, 1, msg)
            self._CKgrkdEE(buffer, 2, data_buffer)
            self._JjzDftHc(buffer, 3, topic_map)
            return buffer.get_bytes()

        buffer = AnGBtBxi.allocate(8 + len(msg), True)
        buffer.add_short(Response_20.LOG.int_val)
        buffer.add_byte(1)
        self._JjzDftHc(buffer, 1, msg)
        return buffer.get_bytes()
