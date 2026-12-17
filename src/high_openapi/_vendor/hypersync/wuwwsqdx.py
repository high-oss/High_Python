from .ojwrzycj import Tf3yoPr2
from .hsenums import Response, ResponseStatus, ServerTypes
from .clhcithd import NZRUsy4U
from .hslog import HSLog

class QL2l6FVg(Tf3yoPr2):
    def __init__(self, feed_listener, hs_socket, hs_request, ping_interval, ack_count):
        super().__init__(feed_listener, hs_socket, hs_request, ping_interval, ack_count, ServerTypes.V10)

    def parse_data(self, topic_id, buffer):
        QRWStBgP = Response.value_of(topic_id)

        if QRWStBgP == Response.DATA:
            self.send_acknowledgement(buffer)
            dTUgaUSL = buffer.get_short()
            for i in range(dTUgaUSL):
                end_pos = -1
                try:
                    start_pos = buffer.position()
                    xNZeYGnw = buffer.get_short()
                    end_pos = buffer.position() + xNZeYGnw - 2

                    res_type = buffer.get()
                    if res_type == 83: # 'S'
                        t_id = buffer.get_int()
                        ahBKxRfD = buffer.get_string(buffer.get())

                        topic = NZRUsy4U.create_new_topic(t_id, ahBKxRfD, self.mapping)
                        self.topic_list[t_id] = topic

                        VLuXzYKI = buffer.get()
                        for index in range(VLuXzYKI):
                            topic.set_value_10(index, buffer.get_int())

                        topic.set_multiplier_and_precision()

                        VLuXzYKI = buffer.get()
                        for _ in range(VLuXzYKI):
                            buffer.move_forward(1)
                            buffer.get_string(buffer.get())

                        self.send_data(topic)

                    elif res_type == 85: # 'U'
                        t_id = buffer.get_int()
                        topic = self.topic_list[t_id]
                        if topic is None:
                            buffer.position(end_pos)
                            SpLbFIRx = f"11033::Invalid topic data for tId: {t_id}:{buffer.get_sublist(start_pos, end_pos)}"
                            self.send_request(self.hs_request.log(SpLbFIRx))
                            self.feed_listener.response(ResponseStatus.invalidTopicData.status_code, ResponseStatus.invalidTopicData.message, ResponseStatus.invalidTopicData.response_type)
                            continue
                        else:
                            VLuXzYKI = buffer.get()
                            for index in range(VLuXzYKI):
                                value = buffer.get_int()
                                topic.set_value_10(index, value)
                            self.send_data(topic)
                    else:
                        buffer.position(end_pos)
                        SpLbFIRx = f"11034::Invalid type : {res_type}:{buffer.get_sublist(start_pos, end_pos)}"
                        self.send_request(self.hs_request.log(SpLbFIRx))
                        continue
                except Exception as ex:
                    HSLog.error(f"HSParser10.parseData failed on scrip #{i} : {ex}")
                    if end_pos > 0:
                        buffer.position(end_pos) # skip the bad packet and resume the frame
                    else:
                        break # packet length unreadable - cannot locate the next packet
        else:
            super().parse_data(topic_id, buffer)
