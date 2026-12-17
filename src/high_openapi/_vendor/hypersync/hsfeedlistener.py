from abc import ABC, abstractmethod

class HSFeedListener(ABC):
    @abstractmethod
    def response(self, st_code, msg, response_type, sub=None, data=None):
        pass

    @abstractmethod
    def scrip_data(self, key, ex_chg, token, field_indices, field_values):
        pass

    @abstractmethod
    def depth_data(self, key, ex_chg, token, field_indices, field_values):
        pass

    @abstractmethod
    def index_data(self, key, ex_chg, token, field_indices, field_values):
        pass
