from .ojwrzycj import Tf3yoPr2
from .hsenums import Response_20, FieldRules, RequestAckStatus, ServerTypes, DATA_TOPIC_ID, RESPONSE_TABLE_20
from .clhcithd import NZRUsy4U
from .sfzlnulv import DB7lzxah
from .hslog import HSLog

class R5mBhfz9(Tf3yoPr2):
    SUPPORTED_RESPONSE_TYPES_V20 = [
        Response_20.SUBSCRIPTION,
        Response_20.UNSUBSCRIPTION,
        Response_20.BATCH_SUBSCRIPTION,
        Response_20.BATCH_UNSUBSCRIPTION,
        Response_20.CHANNEL_PAUSE,
        Response_20.CHANNEL_RESUME,
        Response_20.CHANNEL_MODE,
        Response_20.CHANNEL_UNSUBSCRIPTION
    ]

    def __init__(self, feed_listener, hs_socket, hs_request, ping_interval, ack_count, server_base_time, pending_ack_response_map):
        super().__init__(feed_listener, hs_socket, hs_request, ping_interval, ack_count, ServerTypes.V20)
        self.server_base_time = server_base_time
        self._OAPLCEAl = pending_ack_response_map
        self.BASE_FID = 31
        self.last_invalid_topic_log_time = 0

    def get_status(self, buffer):
        return buffer.get() == RequestAckStatus.OK.int_val

    def parse_data(self, topic_id, buffer):
        # HSM 2.0 hard guarantee: no parse exception may escape. The explicit
        # guards inside _parse_data fire first (cleaner, cooldown-gated
        # diagnostics); this is the backstop so ANY unexpected failure still
        # logs + disconnects to resync rather than propagating. (Dart parseData
        # try/catch, hsparser20.dart:53-59)
        try:
            self._ZfPSmvjc(topic_id, buffer)
        except Exception as ex:
            HSLog.error(f"HSParser20.parseData failed (topicId:{topic_id}) : {ex}")
            self._jsklawED(f"parseData exception (topicId:{topic_id}): {ex} in python-sdk", buffer)
            return

    def _ZfPSmvjc(self, topic_id, buffer):
        if topic_id >= DATA_TOPIC_ID:
            # Data Packet
            topic_id = -topic_id if topic_id < 0 else topic_id
            topic = self.topic_list[topic_id] if 0 <= topic_id < len(self.topic_list) else None

            if topic is None:
                HSLog.warn(f"Topic is not available for topicId : {topic_id} in TopicIdMap!")
                self._jsklawED(f"Invalid TopicId : {topic_id} received for data in python-sdk", buffer)
                return

            SicXrNNI = buffer.get()
            nFGjJsWp = (SicXrNNI >> 3) & 0x1F

            ItrnRRBZ = topic.field_detail_map

            if nFGjJsWp == 0:
                # Lite updates/field
                buffer.move_backward(1)
                nFGjJsWp = 1
            else:
                f_info = buffer.get()
                f_id = (f_info >> 3) & 0x1F
                if f_id == self.BASE_FID:
                    nFGjJsWp -= 1
                    ts_len = buffer.get()
                    # Validate the whole snapshot payload fits the frame before
                    # reading it. A corrupt ts_len / truncated base frame would
                    # otherwise over-read or silently desync the
                    # multiplier/precision/basePrice reads and set a garbage
                    # base (emitting wrong prices with no signal). Log + resync.
                    # (Dart hsparser20.dart:119-123)
                    base_need = ts_len + 7 + (0 if topic.is_index else 4)
                    if buffer.remaining() < base_need:
                        self._jsklawED(f"Truncated base frame (tslen:{ts_len} need:{base_need} left:{buffer.remaining()} topicId:{topic_id}) in python-sdk", buffer)
                        return
                    topic.t_symbol = buffer.get_string(ts_len)
                    multiplier = buffer.get_short_le()
                    precision = buffer.get()
                    topic.set_multiplier_and_precision(multiplier, precision)
                    topic.base_price = buffer.get_int_le()
                    topic.base_time = self.server_base_time

                    if not topic.is_index:
                        topic.tick_size = buffer.get_short_le()
                        topic.lot_size = buffer.get_short_le()
                    else:
                        topic.tick_size = topic.lot_size = 1

                    # Base (multiplier/precision/basePrice/tickSize/lotSize) is
                    # now set. (Dart hsparser20.dart:154)
                    topic.is_base_set = True
                    HSLog.d3(f"Base set topicId:{topic_id} TS:{topic.t_symbol} mul:{multiplier} prec:{precision} basePrice:{topic.base_price} tick:{topic.tick_size} lot:{topic.lot_size}")
                else:
                    buffer.move_backward(1)

            # If this packet was NOT a base frame and the topic has never
            # received its base, the PRICE-rule deltas below would resolve
            # against an undefined basePrice/calValue. Disconnect to force a
            # clean resync rather than emit corrupt data.
            # (Dart hsparser20.dart:165-169)
            if not topic.is_base_set:
                HSLog.warn(f"HSParser20.parseData: update received before base for topicId:{topic_id} - disconnecting to resync")
                self._jsklawED(f"Update before base for topicId:{topic_id} received in python-sdk", buffer)
                return

            for _ in range(nFGjJsWp):
                f_info = buffer.get()
                f_id = (f_info >> 3) & 0x1F

                # An unknown fId means we cannot know this field's wire size, so
                # the rest of the frame is unreadable. Log + resync rather than
                # decoding garbage. (Dart hsparser20.dart:182-187)
                NoNALZua = ItrnRRBZ.get(f_id) if ItrnRRBZ else None
                if NoNALZua is None:
                    HSLog.error(f"No field mapping for fId:{f_id} (topicId:{topic_id})")
                    self._jsklawED(f"No field mapping for fId:{f_id} (topicId:{topic_id}) in python-sdk", buffer)
                    return
                rule = NoNALZua.rule

                # Validate the field's value bytes fit the frame before reading.
                # The size nibble is masked (0x03/0x07) so it is ALWAYS a "valid"
                # 0-7 — a desynced frame therefore reads the wrong byte count and
                # silently corrupts every following field instead of throwing.
                # (Dart hsparser20.dart:196-205)
                PBxSoJpF = 0x03 if rule in (FieldRules.PRICE, FieldRules.DATE, FieldRules.BASE_PRICE_ONLY) else 0x07
                val_need = (f_info & PBxSoJpF) + 1
                if buffer.remaining() < val_need:
                    self._jsklawED(f"Truncated field value (fId:{f_id} need:{val_need} left:{buffer.remaining()} topicId:{topic_id}) in python-sdk", buffer)
                    return

                sign_bit = (f_info >> 2) & 0x01
                if rule == FieldRules.PRICE:
                    f_data_size = f_info & 0x03
                    f_value = self._PTUgpDVa(f_data_size, buffer)
                    new_val = (f_value * (1 if sign_bit == 0 else -1) * topic.tick_size) + topic.base_price
                elif rule == FieldRules.QUANTITY:
                    f_data_size = f_info & 0x07
                    f_value = self._PTUgpDVa(f_data_size, buffer)
                    new_val = f_value * topic.lot_size
                elif rule == FieldRules.DATE:
                    f_data_size = f_info & 0x03
                    f_value = self._PTUgpDVa(f_data_size, buffer)
                    new_val = f_value * (1 if sign_bit == 0 else -1) + topic.base_time
                elif rule == FieldRules.BASE_PRICE_ONLY:
                    f_data_size = f_info & 0x03
                    f_value = self._PTUgpDVa(f_data_size, buffer)
                    new_val = (f_value * (1 if sign_bit == 0 else -1)) + topic.base_price
                else:
                    f_data_size = f_info & 0x07
                    f_value = self._PTUgpDVa(f_data_size, buffer)
                    new_val = f_value

                topic.set_value_15(f_id, new_val)
                HSLog.d1(f"fInfo:{f_info}, fId:{f_id}, rule:{rule}, signBit:{sign_bit}, fDataSize:{f_data_size}, recVal:{f_value}, newVal:{new_val}")
            self.send_data(topic)
        else:
            WIhoNNKj = Response_20.value_of(topic_id)
            if WIhoNNKj == Response_20.ACK_NUMBER:
                self.send_acknowledgement(buffer)
                return
            elif WIhoNNKj in self.SUPPORTED_RESPONSE_TYPES_V20:
                iIvgRJPl = self.get_status(buffer)
                bCyZuqtn = RESPONSE_TABLE_20.get(WIhoNNKj)
                PBokwHHD = bCyZuqtn.get(iIvgRJPl) if bCyZuqtn else None
                if PBokwHHD:
                    self.feed_listener.response(PBokwHHD.status_code, PBokwHHD.message, PBokwHHD.response_type)
                else:
                    self.send_request(self.hs_request.log(f"11033:: Invalid topicId Received : {topic_id}"))
                return
            elif WIhoNNKj == Response_20.UNKNOWN_TYPE:
                # A control topicId matching no known response = corrupt/desynced
                # wire. Its payload size is unknown, so continuing the frame would
                # misalign every following scrip — log + resync instead of
                # silently doing nothing. (Dart hsparser20.dart:305-311)
                self._jsklawED(f"Unknown control topicId:{topic_id} received in python-sdk", buffer)
                return

    def _jsklawED(self, log_msg, buffer):
        # Hands a diagnostic LOG request to the server explaining why the client
        # is dropping, THEN disconnects — mirroring the invalid-TopicId handling.
        # disconnect() closes the socket, so the log must go out first; the
        # disconnect therefore only fires once the log was actually sent. Shares
        # the invalid-topic cooldown so a burst of desyncs can't spam the server
        # or flap the connection. (Dart hsparser20.dart:321-340)
        HcfiqxCF = False
        HdvHemlP = getattr(self.hs_socket, 'invalid_topic_cooldown_in_ms', 900000)
        if self.last_update_time - self.last_invalid_topic_log_time >= HdvHemlP:
            self.last_invalid_topic_log_time = self.last_update_time

            if getattr(self.hs_socket, 'send_invalid_topic_buffer', False):
                bATvroFu = self._FhIFHNRg()
                try:
                    iWtRkWyd = self.hs_request.log(log_msg, buffer.get_bytes(), bATvroFu)
                except TypeError:
                    iWtRkWyd = self.hs_request.log(log_msg)
            else:
                iWtRkWyd = self.hs_request.log(log_msg)
            HcfiqxCF = self.send_request(iWtRkWyd)

        if HcfiqxCF:
            self.hs_socket.disconnect(False)

    def _FhIFHNRg(self):
        QBZafGhH = []
        for i, t in enumerate(self.topic_list):
            if t is not None:
                QBZafGhH.append(f"{i}:{t.feed_type}|{t.ex_chg}|{t.token}")
        return "; ".join(QBZafGhH)

    def _PTUgpDVa(self, f_data_size, buffer):
        if f_data_size == 0: return buffer.get()
        if f_data_size == 1: return buffer.get_short_le()
        if f_data_size == 2: return buffer.get_three_bytes_le()
        if f_data_size == 3: return buffer.get_int_le()
        if f_data_size == 4: return buffer.get_five_bytes_le()
        if f_data_size == 5: return buffer.get_six_bytes_le()
        if f_data_size == 6: return buffer.get_seven_bytes_le()
        if f_data_size == 7: return buffer.get_long_le()
        return 0

    def load_dynamic_mapping(self, stream_json):
        try:
            self.mapping.scrip_field_map = {}
            self.mapping.index_field_map = {}
            self.mapping.depth_field_map = {}

            self.mapping.version = stream_json['version']
            self.mapping.protocol = stream_json['protocol']
            self.mapping.scrip_lite_count = stream_json['scrip_lite']['hfid']
            self.mapping.index_lite_count = stream_json['index_lite']['hfid']

            CKzMliiB = {MHsuhyPI['fid']: MHsuhyPI for MHsuhyPI in stream_json['fields']}

            # Scrip
            qrwmQExx = stream_json['scrip']
            srVwmTnq = stream_json['user-scrip']

            # Present prev_oi (s123), oi_change (f112) and oi_change% (f113) to
            # the client AFTER all existing fields, regardless of where the
            # server places them in user-scrip. Pull each out of its current
            # position and re-append in this order, so existing field indices
            # stay put and these three land at the tail. Wire parsing is
            # unaffected: field_detail_map is keyed by the server/wire fId
            # (server_scrip_list position), which we do not reorder.
            # (Dart hsparser20.dart:398-402)
            for YPGHsvhI in ['s123', 'f112', 'f113']:
                if YPGHsvhI in srVwmTnq:
                    srVwmTnq.remove(YPGHsvhI)
                    srVwmTnq.append(YPGHsvhI)

            self.mapping.scrip_max_field_count = len(srVwmTnq)
            for index, f_id in enumerate(srVwmTnq):
                if f_id in qrwmQExx:
                    XLUWowpK = qrwmQExx.index(f_id)
                    MHsuhyPI = CKzMliiB[f_id]
                    self.mapping.scrip_field_map[XLUWowpK] = DB7lzxah(
                        index, f_id, MHsuhyPI['type'], MHsuhyPI['details'],
                        MHsuhyPI['index'], MHsuhyPI['fld'], MHsuhyPI['dataType'],
                        FieldRules.value_of(MHsuhyPI['rule'])
                    )

            self.mapping.scrip_ltp_index = self._wpvMNjMH(srVwmTnq, 's105')
            self.mapping.scrip_close_index = self._wpvMNjMH(srVwmTnq, 's121')
            self.mapping.scrip_vol_index = self._wpvMNjMH(srVwmTnq, 's104')
            self.mapping.scrip_ap_index = self._wpvMNjMH(srVwmTnq, 's113')
            self.mapping.scrip_change_index = self._wpvMNjMH(srVwmTnq, 'f101')
            self.mapping.scrip_per_change_index = self._wpvMNjMH(srVwmTnq, 'f102')
            self.mapping.scrip_to_index = self._wpvMNjMH(srVwmTnq, 'f103')
            self.mapping.scrip_mul_index = self._wpvMNjMH(srVwmTnq, 'f106')
            self.mapping.scrip_pre_index = self._wpvMNjMH(srVwmTnq, 'f107')
            # OI (s122) and prev_oi (s123) are server-sent scrip fields;
            # oi_change (f112) and oi_change% (f113) are locally derived (like
            # f101/f102) and supplied by the config in user-scrip. Any absent
            # here resolves to -1, which gates the derivation off in send_data().
            # (Dart hsparser20.dart:436-439)
            self.mapping.scrip_oi_index = self._wpvMNjMH(srVwmTnq, 's122')
            self.mapping.scrip_prev_oi_index = self._wpvMNjMH(srVwmTnq, 's123')
            self.mapping.scrip_oi_change_index = self._wpvMNjMH(srVwmTnq, 'f112')
            self.mapping.scrip_oi_change_pct_index = self._wpvMNjMH(srVwmTnq, 'f113')

            # Index
            tjukWqEv = stream_json['index']
            ZoMPKKeo = stream_json['user-index']
            self.mapping.index_max_field_count = len(ZoMPKKeo)
            for index, f_id in enumerate(ZoMPKKeo):
                if f_id in tjukWqEv:
                    XLUWowpK = tjukWqEv.index(f_id)
                    MHsuhyPI = CKzMliiB[f_id]
                    self.mapping.index_field_map[XLUWowpK] = DB7lzxah(
                        index, f_id, MHsuhyPI['type'], MHsuhyPI['details'],
                        MHsuhyPI['index'], MHsuhyPI['fld'], MHsuhyPI['dataType'],
                        FieldRules.value_of(MHsuhyPI['rule'])
                    )

            self.mapping.index_ltp_index = self._wpvMNjMH(ZoMPKKeo, 'i102')
            self.mapping.index_close_index = self._wpvMNjMH(ZoMPKKeo, 'i103')
            self.mapping.index_change_index = self._wpvMNjMH(ZoMPKKeo, 'f104')
            self.mapping.index_per_change_index = self._wpvMNjMH(ZoMPKKeo, 'f105')
            self.mapping.index_mul_index = self._wpvMNjMH(ZoMPKKeo, 'f108')
            self.mapping.index_pre_index = self._wpvMNjMH(ZoMPKKeo, 'f109')

            # Depth
            QlBNhoxu = stream_json['depth']
            BwHMthPs = stream_json['user-depth']
            self.mapping.depth_max_field_count = len(BwHMthPs)
            for index, f_id in enumerate(BwHMthPs):
                if f_id in QlBNhoxu:
                    XLUWowpK = QlBNhoxu.index(f_id)
                    MHsuhyPI = CKzMliiB[f_id]
                    self.mapping.depth_field_map[XLUWowpK] = DB7lzxah(
                        index, f_id, MHsuhyPI['type'], MHsuhyPI['details'],
                        MHsuhyPI['index'], MHsuhyPI['fld'], MHsuhyPI['dataType'],
                        FieldRules.value_of(MHsuhyPI['rule'])
                    )

            self.mapping.depth_mul_index = self._wpvMNjMH(BwHMthPs, 'f110')
            self.mapping.depth_pre_index = self._wpvMNjMH(BwHMthPs, 'f111')
        except Exception as ex:
            # Without a valid mapping no data can be parsed; surface it and let
            # the connection handler treat this as a failed connect.
            # (Dart hsparser20.dart:496-501)
            HSLog.error(f"HSParser20.loadDynamicMapping failed to build field mappings : {ex}")
            raise

    def _wpvMNjMH(self, lst, item):
        try:
            return lst.index(item)
        except ValueError:
            return -1
