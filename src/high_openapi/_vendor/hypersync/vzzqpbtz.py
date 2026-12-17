from .pipdzzql import KDPZci1m
from .bjvpdipp import AnGBtBxi
from .hsenums import Response


class IcL9Km5O(KDPZci1m):
    def __init__(self):
        self.hs_parser = None
        self.hs_auth_data_model = None
        self.ping = bytes([0, 1, Response.PING.int_val])

    def set_hs_parser_instance(self, hs_parser):
        self.hs_parser = hs_parser

    def channel_mode(self, req_type, channel_mode, channels):
        return None

    def channel_unsubscribe(self, req_type, channels):
        return None

    def batch_subs_or_unsubs(self, req_type):
        return None

    def reconnection(self, x_access_token, user_type, session_id, last_req_id, ack_count, source=KDPZci1m.SRC, device_id=KDPZci1m.SRC):
        return None

    def ack(self, msg_num):
        buffer = AnGBtBxi.allocate(11, True)
        buffer.add_byte(Response.ACK.int_val)
        buffer.add_byte(1)
        self._xHnHJKuD(buffer, 1, msg_num)
        return buffer.get_bytes()

    def auth_x_access_token(self, x_access_token, user_type, source=KDPZci1m.SRC, device_id=KDPZci1m.SRC):
        buffer = AnGBtBxi.allocate(29 + len(x_access_token) + len(device_id) + len(source), True)
        buffer.add_byte(Response.CONNECTION_GBL.int_val)
        buffer.add_byte(6)
        self._JjzDftHc(buffer, 1, x_access_token)
        self._tYkuiSqG(buffer, 2, user_type.int_val)
        self._tYkuiSqG(buffer, 3, 1)
        self._JjzDftHc(buffer, 4, source)
        self._JjzDftHc(buffer, 5, device_id)
        self._DlARjfqQ(buffer, 6)
        return buffer.get_bytes()

    def auth_jwt(self, jwt, redis_key, user_type, source=KDPZci1m.SRC, device_id=KDPZci1m.SRC):
        buffer = AnGBtBxi.allocate(23 + len(redis_key) + len(jwt) + len(source) + len(device_id), True)
        buffer.add_byte(Response.CONNECTION_GBL.int_val)
        buffer.add_byte(6)
        self._JjzDftHc(buffer, 1, jwt)
        self._JjzDftHc(buffer, 2, redis_key)
        self._tYkuiSqG(buffer, 3, user_type.int_val)
        self._tYkuiSqG(buffer, 4, 1)
        self._JjzDftHc(buffer, 5, source)
        self._JjzDftHc(buffer, 6, device_id)
        return buffer.get_bytes()

    def subs_or_unsubs(self, scrips, req_type, feed_type, channel):
        sEKVeWwT = self._GNoHjoaX(scrips, feed_type)
        buffer = AnGBtBxi.allocate(11 + len(sEKVeWwT), True)
        buffer.add_byte(req_type.int_val)
        buffer.add_byte(2)
        self._CKgrkdEE(buffer, 1, sEKVeWwT)
        self._tYkuiSqG(buffer, 2, channel)
        return buffer.get_bytes()

    def _GNoHjoaX(self, scrips, feed_type):
        oPtBBIEQ = []
        jhwWyzAi = 0
        prefix = feed_type.val
        for scrip in scrips:
            etKrAVLH = f"{prefix}|{scrip}"
            oPtBBIEQ.append(etKrAVLH)
            jhwWyzAi += len(etKrAVLH) + 1

        XfGjGVUK = len(oPtBBIEQ)
        KoWgpQzT = bytearray(jhwWyzAi + 2)
        bhzuudrF = 0
        KoWgpQzT[bhzuudrF] = (XfGjGVUK >> 8) & 255
        KoWgpQzT[bhzuudrF+1] = XfGjGVUK & 255
        bhzuudrF += 2

        for scrip in oPtBBIEQ:
            cqnIUvAl = scrip.encode('utf-8')
            KoWgpQzT[bhzuudrF] = len(cqnIUvAl)
            bhzuudrF += 1
            KoWgpQzT[bhzuudrF:bhzuudrF+len(cqnIUvAl)] = cqnIUvAl
            bhzuudrF += len(cqnIUvAl)
        return KoWgpQzT

    def channel_pause_resume(self, channels, req_type):
        buffer = AnGBtBxi.allocate(15, True)
        buffer.add_byte(req_type.int_val)
        buffer.add_byte(1)
        dfSEcYlm = 0
        for channel in channels:
            if 0 < channel < 64:
                dfSEcYlm |= (1 << channel)
        self._QRIULZvw(buffer, 1, dfSEcYlm)
        return buffer.get_bytes()

    def op_chain(self, scrip, strike_price, higher_strikes, lower_strikes, channel):
        hasdackr = scrip.get_key()
        buffer = AnGBtBxi.allocate(30 + len(hasdackr), True)
        buffer.add_byte(Response.OPC_SUBSCRIPTION.int_val)
        buffer.add_byte(5)
        self._JjzDftHc(buffer, 1, hasdackr)
        self._QRIULZvw(buffer, 2, strike_price)
        self._tYkuiSqG(buffer, 3, higher_strikes)
        self._tYkuiSqG(buffer, 4, lower_strikes)
        self._tYkuiSqG(buffer, 5, channel)
        return buffer.get_bytes()

    def snapshot(self, req_type, scrips, feed_type):
        ZtDzdmfz = self._GNoHjoaX(scrips, feed_type)
        buffer = AnGBtBxi.allocate(7 + len(ZtDzdmfz), True)
        buffer.add_byte(req_type.int_val)
        buffer.add_byte(1)
        self._CKgrkdEE(buffer, 1, ZtDzdmfz)
        return buffer.get_bytes()

    def throttling_interval(self, time_val):
        buffer = AnGBtBxi.allocate(11, True)
        buffer.add_byte(Response.THROTTLING.int_val)
        buffer.add_byte(1)
        self._xHnHJKuD(buffer, 1, time_val)
        return buffer.get_bytes()

    def log(self, msg, data_buffer=None, topic_map=None):
        buffer = AnGBtBxi.allocate(7 + len(msg), True)
        buffer.add_byte(Response.LOG.int_val)
        buffer.add_byte(1)
        self._JjzDftHc(buffer, 1, msg)
        return buffer.get_bytes()
