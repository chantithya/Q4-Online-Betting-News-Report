# import requests

# TOKEN = '8500425049:AAFPF4iTdEHuGmcLwC_Q37Cq_lWJC7yDpyA' 
TOKEN = '7784236817:AAHFRLvPKVGNotObDrSQ6JlSPrcPulZyx2Y' 

# CHAT_ID = '2129925386'
# CHAT_ID = '-5016818700'
CHAT_ID = '2129925386'

# import requests
# url = f"https://api.telegram.org/bot{TOKEN}/getUpdates"
# print(requests.get(url).json())

import requests

message = 'hello from telegram bot'
url = f'https://api.telegram.org/bot{TOKEN}/sendMessage?chat_id={CHAT_ID}&text={message}'

r = requests.get(url)
print(r.json())