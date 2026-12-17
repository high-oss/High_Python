from .vnjrehfk import XD6f9VMk
from .bjvpdipp import AnGBtBxi


class HbUSLPdo(XD6f9VMk):
    def channel_mode(self, req_type, channel_mode, channels):
        buffer = AnGBtBxi.allocate(19, True)
        buffer.add_byte(req_type.int_val)
        buffer.add_byte(2)
        YPwBjVAX = 0
        for channel in channels:
            if 0 < channel < 64:
                YPwBjVAX |= (1 << channel)
        self._QRIULZvw(buffer, 1, YPwBjVAX)
        self._tYkuiSqG(buffer, 2, channel_mode.int_val)
        return buffer.get_bytes()
