import struct

class AnGBtBxi:
    def __init__(self, data=None):
        self._UjUkxIhc = bytearray(data) if data else bytearray()
        self._Bfdleylr = 0
        self._VdpTVakO = 0

    @classmethod
    def wrap(cls, data):
        return cls(data)

    @classmethod
    def allocate(cls, size, reserve_data_len_in_short=False):
        buffer = cls(bytearray(size))
        if reserve_data_len_in_short:
            HCMYxztN = size - 2
            buffer._UjUkxIhc[0] = (HCMYxztN >> 8) & 255
            buffer._UjUkxIhc[1] = HCMYxztN & 255
            buffer._Bfdleylr = 2
        return buffer

    def assign(self, data):
        self._UjUkxIhc = bytearray(data)
        self._Bfdleylr = 0

    def mark_position(self):
        self._VdpTVakO = self._Bfdleylr
        self._Bfdleylr += 2

    def reset_mark_position(self):
        self._Bfdleylr = self._VdpTVakO
        self._VdpTVakO = 0
        return self._Bfdleylr

    def get(self):
        val = self._UjUkxIhc[self._Bfdleylr]
        self._Bfdleylr += 1
        return val

    def get_short(self):
        return self.get_short_be()

    def get_short_le(self):
        val = struct.unpack_from('<H', self._UjUkxIhc, self._Bfdleylr)[0]
        self._Bfdleylr += 2
        return val

    def get_short_be(self):
        val = struct.unpack_from('>H', self._UjUkxIhc, self._Bfdleylr)[0]
        self._Bfdleylr += 2
        return val

    def get_three_bytes(self):
        return self.get_three_bytes_be()

    def get_three_bytes_le(self):
        val = self._UjUkxIhc[self._Bfdleylr] | (self._UjUkxIhc[self._Bfdleylr + 1] << 8) | (self._UjUkxIhc[self._Bfdleylr + 2] << 16)
        self._Bfdleylr += 3
        return val

    def get_three_bytes_be(self):
        val = (self._UjUkxIhc[self._Bfdleylr] << 16) | (self._UjUkxIhc[self._Bfdleylr + 1] << 8) | self._UjUkxIhc[self._Bfdleylr + 2]
        self._Bfdleylr += 3
        return val

    def get_int(self):
        return self.get_int_be()

    def get_int_le(self):
        val = struct.unpack_from('<I', self._UjUkxIhc, self._Bfdleylr)[0]
        self._Bfdleylr += 4
        return val

    def get_int_be(self):
        val = struct.unpack_from('>I', self._UjUkxIhc, self._Bfdleylr)[0]
        self._Bfdleylr += 4
        return val

    def get_five_bytes(self):
        return self.get_five_bytes_be()

    def get_five_bytes_le(self):
        val = int.from_bytes(self._UjUkxIhc[self._Bfdleylr:self._Bfdleylr+5], 'little')
        self._Bfdleylr += 5
        return val

    def get_five_bytes_be(self):
        val = int.from_bytes(self._UjUkxIhc[self._Bfdleylr:self._Bfdleylr+5], 'big')
        self._Bfdleylr += 5
        return val

    def get_six_bytes(self):
        return self.get_six_bytes_be()

    def get_six_bytes_le(self):
        val = int.from_bytes(self._UjUkxIhc[self._Bfdleylr:self._Bfdleylr+6], 'little')
        self._Bfdleylr += 6
        return val

    def get_six_bytes_be(self):
        val = int.from_bytes(self._UjUkxIhc[self._Bfdleylr:self._Bfdleylr+6], 'big')
        self._Bfdleylr += 6
        return val

    def get_seven_bytes(self):
        return self.get_seven_bytes_be()

    def get_seven_bytes_le(self):
        val = int.from_bytes(self._UjUkxIhc[self._Bfdleylr:self._Bfdleylr+7], 'little')
        self._Bfdleylr += 7
        return val

    def get_seven_bytes_be(self):
        val = int.from_bytes(self._UjUkxIhc[self._Bfdleylr:self._Bfdleylr+7], 'big')
        self._Bfdleylr += 7
        return val

    def get_long(self):
        return self.get_long_be()

    def get_long_le(self):
        val = struct.unpack_from('<q', self._UjUkxIhc, self._Bfdleylr)[0]
        self._Bfdleylr += 8
        return val

    def get_long_be(self):
        val = struct.unpack_from('>q', self._UjUkxIhc, self._Bfdleylr)[0]
        self._Bfdleylr += 8
        return val

    def get_string(self, length):
        val = self._UjUkxIhc[self._Bfdleylr : self._Bfdleylr + length].decode('utf-8')
        self._Bfdleylr += length
        return val

    def get_bytes(self, length=None):
        if length is None:
            return self._UjUkxIhc
        val = self._UjUkxIhc[self._Bfdleylr : self._Bfdleylr + length]
        self._Bfdleylr += length
        return val

    def get_sublist(self, start, end=None):
        return self._UjUkxIhc[start:] if end is None else self._UjUkxIhc[start:end]

    def position(self, new_pos=-1):
        if new_pos >= 0:
            self._Bfdleylr = new_pos
        return self._Bfdleylr

    def remaining(self):
        return len(self._UjUkxIhc) - self._Bfdleylr

    def move_forward(self, length):
        self._Bfdleylr += length
        return self._Bfdleylr

    def move_backward(self, length):
        self._Bfdleylr -= length
        return self._Bfdleylr

    def clear(self):
        self._Bfdleylr = 0

    def add_byte(self, b):
        self._UjUkxIhc[self._Bfdleylr] = b & 0xFF
        self._Bfdleylr += 1

    def add_byte_at_pos(self, pos, b):
        self._UjUkxIhc[pos] = b & 0xFF

    def add_char(self, value):
        self.add_byte(value)

    def add_char_at_pos(self, pos, value):
        self.add_byte_at_pos(pos, value)

    def add_short(self, value):
        self.add_short_be(value)

    def add_short_be(self, value):
        # struct.pack_into('>H', self._data, self._pos, value)
        struct.pack_into('>H', self._UjUkxIhc, self._Bfdleylr, value & 0xFFFF)
        self._Bfdleylr += 2

    def add_short_le(self, value):
        struct.pack_into('<H', self._UjUkxIhc, self._Bfdleylr, value)
        self._Bfdleylr += 2

    def add_int(self, value):
        self.add_int_be(value)

    def add_int_be(self, value):
        struct.pack_into('>i', self._UjUkxIhc, self._Bfdleylr, value)
        self._Bfdleylr += 4

    def add_int_le(self, value):
        struct.pack_into('<i', self._UjUkxIhc, self._Bfdleylr, value)
        self._Bfdleylr += 4

    def add_long(self, value):
        self.add_long_be(value)

    def add_long_be(self, value):
        struct.pack_into('>q', self._UjUkxIhc, self._Bfdleylr, value)
        self._Bfdleylr += 8

    def add_long_le(self, value):
        struct.pack_into('<q', self._UjUkxIhc, self._Bfdleylr, value)
        self._Bfdleylr += 8

    def add_string(self, value):
        VbzHnpEn = value.encode('utf-8')
        for wggpLdCe in VbzHnpEn:
            self._UjUkxIhc[self._Bfdleylr] = wggpLdCe
            self._Bfdleylr += 1

    def add_byte_arr(self, value):
        for zGoPsxCf in value:
            self._UjUkxIhc[self._Bfdleylr] = zGoPsxCf
            self._Bfdleylr += 1

    def add_byte_arr_with_length(self, value, length):
        for i in range(length):
            self._UjUkxIhc[self._Bfdleylr] = value[i]
            self._Bfdleylr += 1
