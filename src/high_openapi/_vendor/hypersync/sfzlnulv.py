from .hsenums import FieldRules

class DB7lzxah:
    def __init__(self, user_index, fid, type_str, details, internal_index, fld, data_type, rule=FieldRules.UNMODIFIED):
        self.user_index = user_index
        self.fid = fid
        self.type = type_str
        self.details = details
        self.internal_index = internal_index
        self.fld = fld
        self.data_type = data_type
        self.rule = rule

    def __str__(self):
        return (f'user_index:{self.user_index}, fid:{self.fid}, type:{self.type}, '
                f'details:{self.details}, internal_index:{self.internal_index}, '
                f'fId:{self.fld}, data_type:{self.data_type}, rule:{self.rule}')
