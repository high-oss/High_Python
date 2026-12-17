class KDPZci1m:
    VERSION = "7.0.0"
    SRC = "PythonSDK-v" + VERSION
    # SDK_TYPE MUST be a server-recognised type. Known assignments: Java=4, JS/Go=5,
    # Dart=6, C#=7, Go=8, PHP=9. A type the server does not recognise gets a stripped
    # CONNECTION_GBL ack (no maxScrips) -- see MEMORY note.
    SDK_TYPE = 3

    def _tYkuiSqG(self, buffer_ref, f_id, value):
        buffer_ref.add_byte(f_id)
        buffer_ref.add_short(1)
        buffer_ref.add_byte(value)

    def _ZHlEQGRf(self, buffer_ref, f_id, value):
        buffer_ref.add_byte(f_id)
        buffer_ref.add_short(2)
        buffer_ref.add_short(value)

    def _xHnHJKuD(self, buffer_ref, f_id, value):
        buffer_ref.add_byte(f_id)
        buffer_ref.add_short(4)
        buffer_ref.add_int(value)

    def _QRIULZvw(self, buffer_ref, f_id, value):
        buffer_ref.add_byte(f_id)
        buffer_ref.add_short(8)
        buffer_ref.add_long(value)

    def _JjzDftHc(self, buffer_ref, f_id, value):
        buffer_ref.add_byte(f_id)
        buffer_ref.add_short(len(value))
        buffer_ref.add_string(value)

    def _CKgrkdEE(self, buffer_ref, f_id, value):
        buffer_ref.add_byte(f_id)
        buffer_ref.add_short(len(value))
        buffer_ref.add_byte_arr(value)

    def _DlARjfqQ(self, buffer_ref, f_id):
        buffer_ref.add_byte(f_id)
        buffer_ref.add_short(5)
        buffer_ref.add_byte(KDPZci1m.SDK_TYPE)
        buffer_ref.add_int(self.get_sdk_int_version())

    def get_sdk_int_version(self):
        qfRwtaee = [int(zrbXBJKt) for zrbXBJKt in KDPZci1m.VERSION.split('.')]
        ClPjpeng, tcUoalgn, fBWjDsOt = qfRwtaee[0], qfRwtaee[1], qfRwtaee[2]
        return ClPjpeng * 10000 + tcUoalgn * 100 + fBWjDsOt
