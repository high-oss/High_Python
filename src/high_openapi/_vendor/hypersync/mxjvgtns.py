class GLmjYsli:
    def __init__(self):
        self.version = "v1.0"
        self.protocol = "v1.0"
        self.scrip_lite_count = -1
        self.index_lite_count = -1
        self.scrip_ltp_index = 5
        self.scrip_close_index = 21
        self.scrip_change_index = 25
        self.scrip_per_change_index = 26
        self.scrip_vol_index = 4
        self.scrip_ap_index = 13
        self.scrip_to_index = 27
        self.scrip_mul_index = 23
        self.scrip_pre_index = 24
        self.scrip_oi_index = -1
        self.scrip_prev_oi_index = -1
        self.scrip_oi_change_index = -1
        self.scrip_oi_change_pct_index = -1

        self.index_ltp_index = 2
        self.index_close_index = 3
        self.index_change_index = 10
        self.index_per_change_index = 11
        self.index_mul_index = 8
        self.index_pre_index = 9

        self.depth_mul_index = 32
        self.depth_pre_index = 33

        self.scrip_max_field_count = 28
        self.index_max_field_count = 12
        self.depth_max_field_count = 34

        self.scrip_field_map = None
        self.index_field_map = None
        self.depth_field_map = None
