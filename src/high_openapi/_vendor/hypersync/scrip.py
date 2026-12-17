class Scrip:
    def __init__(self, exchange, token, exp_date):
        self.exchange = exchange
        self.token = token
        self.exp_date = exp_date

    def get_key(self):
        return f"{self.exchange}|{self.token}|{self.exp_date}"
