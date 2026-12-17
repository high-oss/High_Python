import math


class NZRUsy4U:
    TRASH_VALUE = 2147483648

    def __init__(self, topic_id, server_key, mapping, feed_type=None, ex_chg=None, token=None):
        self.topic_id = topic_id
        self.key = None  # key -> nse_cm|22
        self.server_key = server_key  # server_key -> sf|nse_cm|22
        self.ex_chg = ex_chg
        self.token = token
        self.feed_type = feed_type
        self.t_symbol = ""
        self.cal_value = 0
        self.data_array = None
        self.update_flag_array = None
        self.field_detail_map = None
        self.mul_index = -1
        self.pre_index = -1

        self.is_index = False

        self.base_price = 0
        self.lot_size = 1
        self.tick_size = 1
        self.base_time = 0

        # True once this topic's BASE/snapshot frame (multiplier/precision/basePrice)
        # has been received. v2.0 PRICE fields are deltas off basePrice, so an update
        # arriving before the base means the data cannot be reconstructed.
        self.is_base_set = False

        self.lite_f_count = -1

        self.key = self.server_key[3:]

        if self.feed_type is None or self.ex_chg is None or self.token is None:
            fSTUnpbX = self.server_key.split("|")
            if len(fSTUnpbX) >= 3:
                self.feed_type = fSTUnpbX[0]
                self.ex_chg = fSTUnpbX[1]
                self.token = fSTUnpbX[2] + "|" + fSTUnpbX[3] if len(fSTUnpbX) == 4 else fSTUnpbX[2]

        if self.feed_type == 'if':
            DuRSVMmo = mapping.index_max_field_count
            self.field_detail_map = mapping.index_field_map
            self.lite_f_count = mapping.index_lite_count
            self.mul_index = mapping.index_mul_index
            self.pre_index = mapping.index_pre_index
            self.is_index = True
        elif self.feed_type == 'dp':
            DuRSVMmo = mapping.depth_max_field_count
            self.field_detail_map = mapping.depth_field_map
            self.mul_index = mapping.depth_mul_index
            self.pre_index = mapping.depth_pre_index
        else:
            DuRSVMmo = mapping.scrip_max_field_count
            self.field_detail_map = mapping.scrip_field_map
            self.lite_f_count = mapping.scrip_lite_count
            self.mul_index = mapping.scrip_mul_index
            self.pre_index = mapping.scrip_pre_index

        self.data_array = [self.TRASH_VALUE] * DuRSVMmo
        self.update_flag_array = [False] * DuRSVMmo

    def set_value_15(self, index, value):
        qlhYbLwh = self.field_detail_map.get(index) if self.field_detail_map else None
        if qlhYbLwh is not None:
            user_index = qlhYbLwh.user_index
            if self.data_array[user_index] != value and value < self.TRASH_VALUE:
                self.data_array[user_index] = value
                self.update_flag_array[user_index] = True

    def set_value_10(self, index, value):
        if self.data_array[index] != value and value < self.TRASH_VALUE:
            self.data_array[index] = value
            self.update_flag_array[index] = True

    def set_multiplier_and_precision(self, multiplier=None, precision=None):
        if multiplier is not None and precision is not None:
            self.data_array[self.mul_index] = multiplier
            self.data_array[self.pre_index] = precision
            self.update_flag_array[self.mul_index] = True
            self.update_flag_array[self.pre_index] = True

        self.cal_value = int(math.pow(10, self.data_array[self.pre_index])) * self.data_array[self.mul_index] * 100

    @classmethod
    def create_new_topic(cls, topic_id, server_key, mapping, feed_type=None, ex_chg=None, token=None):
        return cls(topic_id, server_key, mapping, feed_type, ex_chg, token)
