from .ojwrzycj import Tf3yoPr2
from .hsenums import Response, ServerTypes
from .clhcithd import NZRUsy4U
from .sfzlnulv import DB7lzxah
from .hslog import HSLog

class WjsFRWPs(Tf3yoPr2):
    def __init__(self, feed_listener, hs_socket, hs_request, ping_interval, ack_count):
        super().__init__(feed_listener, hs_socket, hs_request, ping_interval, ack_count, ServerTypes.V15)

    def parse_data(self, topic_id, buffer):
        IMmlvjeG = Response.value_of(topic_id)

        if IMmlvjeG == Response.DATA:
            self.send_acknowledgement(buffer)
            MpRqRdge = buffer.get_short()
            for i in range(MpRqRdge):
                try:
                    res_type = buffer.get()
                    if res_type == 83: # 'S'
                        t_id = buffer.get_short()
                        beFGRLSj = buffer.get_string(buffer.get())

                        topic = NZRUsy4U.create_new_topic(t_id, beFGRLSj, self.mapping)
                        self.topic_list[t_id] = topic

                        MscwIDZc = buffer.get()
                        for index in range(MscwIDZc):
                            topic.set_value_15(index, buffer.get_int())

                        buffer.get_short() # String fields length
                        multiplier = buffer.get_short()
                        precision = buffer.get()

                        topic.set_multiplier_and_precision(multiplier, precision)

                        for _ in range(3):
                            buffer.get_string(buffer.get())
                        self.send_data(topic)

                    elif res_type == 85 or res_type == 76: # 'U' or 'L'
                        t_id = buffer.get_short()
                        topic = self.topic_list[t_id]
                        if topic is None:
                            qJGCRVDG = f"11033::Invalid topic:{t_id}, pos:{buffer.position()}, data:{buffer.get_sublist(0)}"
                            self.send_request(self.hs_request.log(qJGCRVDG))
                            continue
                        else:
                            MscwIDZc = buffer.get() if res_type == 85 else topic.lite_f_count
                            for index in range(MscwIDZc):
                                topic.set_value_15(index, buffer.get_int())

                            self.send_data(topic)
                    else:
                        qJGCRVDG = f"11034::Invalid type:{res_type}, pos:{buffer.position()}, data:{buffer.get_sublist(0)}"
                        self.send_request(self.hs_request.log(qJGCRVDG))
                        continue
                except Exception as ex:
                    # v1.5 frames have no per-scrip length to skip to, so the
                    # buffer is unrecoverable after a bad read — log and stop
                    # this frame. (Dart hsparser15.dart:84-89)
                    HSLog.error(f"HSParser15.parseData failed on scrip #{i} - stopping frame : {ex}")
                    break
        else:
            super().parse_data(topic_id, buffer)

    def load_dynamic_mapping(self, stream_json):
        self.mapping.scrip_field_map = {}
        self.mapping.index_field_map = {}
        self.mapping.depth_field_map = {}

        self.mapping.version = stream_json['version']
        self.mapping.protocol = stream_json['protocol']
        self.mapping.scrip_lite_count = stream_json['scrip_lite']['hfid']
        self.mapping.index_lite_count = stream_json['index_lite']['hfid']

        bjyPkzgn = {aFnHDNkz['fid']: aFnHDNkz for aFnHDNkz in stream_json['fields']}

        # Scrip
        qIyxylGL = stream_json['scrip']
        NkWWHymR = stream_json['user-scrip']
        self.mapping.scrip_max_field_count = len(NkWWHymR)
        for index, f_id in enumerate(NkWWHymR):
            if f_id in qIyxylGL:
                bBKvNXEb = qIyxylGL.index(f_id)
                aFnHDNkz = bjyPkzgn[f_id]
                self.mapping.scrip_field_map[bBKvNXEb] = DB7lzxah(
                    index, f_id, aFnHDNkz['type'], aFnHDNkz['details'],
                    aFnHDNkz['index'], aFnHDNkz['fld'], aFnHDNkz['dataType']
                )

        self.mapping.scrip_ltp_index = self._wpvMNjMH(NkWWHymR, 's105')
        self.mapping.scrip_close_index = self._wpvMNjMH(NkWWHymR, 's121')
        self.mapping.scrip_vol_index = self._wpvMNjMH(NkWWHymR, 's104')
        self.mapping.scrip_ap_index = self._wpvMNjMH(NkWWHymR, 's113')
        self.mapping.scrip_change_index = self._wpvMNjMH(NkWWHymR, 'f101')
        self.mapping.scrip_per_change_index = self._wpvMNjMH(NkWWHymR, 'f102')
        self.mapping.scrip_to_index = self._wpvMNjMH(NkWWHymR, 'f103')
        self.mapping.scrip_mul_index = self._wpvMNjMH(NkWWHymR, 'f106')
        self.mapping.scrip_pre_index = self._wpvMNjMH(NkWWHymR, 'f107')

        # Index
        xPIiBeWd = stream_json['index']
        kDosaQOd = stream_json['user-index']
        self.mapping.index_max_field_count = len(kDosaQOd)
        for index, f_id in enumerate(kDosaQOd):
            if f_id in xPIiBeWd:
                bBKvNXEb = xPIiBeWd.index(f_id)
                aFnHDNkz = bjyPkzgn[f_id]
                self.mapping.index_field_map[bBKvNXEb] = DB7lzxah(
                    index, f_id, aFnHDNkz['type'], aFnHDNkz['details'],
                    aFnHDNkz['index'], aFnHDNkz['fld'], aFnHDNkz['dataType']
                )

        self.mapping.index_ltp_index = self._wpvMNjMH(kDosaQOd, 'i102')
        self.mapping.index_close_index = self._wpvMNjMH(kDosaQOd, 'i103')
        self.mapping.index_change_index = self._wpvMNjMH(kDosaQOd, 'f104')
        self.mapping.index_per_change_index = self._wpvMNjMH(kDosaQOd, 'f105')
        self.mapping.index_mul_index = self._wpvMNjMH(kDosaQOd, 'f108')
        self.mapping.index_pre_index = self._wpvMNjMH(kDosaQOd, 'f109')

        # Depth
        jUSvyzQh = stream_json['depth']
        KfmXXTEV = stream_json['user-depth']
        self.mapping.depth_max_field_count = len(KfmXXTEV)
        for index, f_id in enumerate(KfmXXTEV):
            if f_id in jUSvyzQh:
                bBKvNXEb = jUSvyzQh.index(f_id)
                aFnHDNkz = bjyPkzgn[f_id]
                self.mapping.depth_field_map[bBKvNXEb] = DB7lzxah(
                    index, f_id, aFnHDNkz['type'], aFnHDNkz['details'],
                    aFnHDNkz['index'], aFnHDNkz['fld'], aFnHDNkz['dataType']
                )

        self.mapping.depth_mul_index = self._wpvMNjMH(KfmXXTEV, 'f110')
        self.mapping.depth_pre_index = self._wpvMNjMH(KfmXXTEV, 'f111')

    def _wpvMNjMH(self, lst, item):
        try:
            return lst.index(item)
        except ValueError:
            return -1
