# import requests
#
# url = "https://ratings-api.uschess.org/api/v1/members/31944202/sections?Offset=0&Size=10"
# r = requests.get(url, timeout=10)
# print(r.status_code)
# print(dict(r.headers))
# print("*******")
# print(r.json())

import csv
from datetime import datetime
from raw_storage import RawStorage

data = RawStorage(section="tournament")
saved_data = data.load()


for key, value in saved_data.items():
    print(value)


