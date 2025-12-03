import requests

# update_new_error_url = f'http://192.168.1.88:5000/error/create_all_error'
# json_map = [{'name': 'A01', 'description': 'System is not ready'},
#             {'name': 'SS01', 'description': 'Lidar is not ready'},
#             {'name': 'V01', 'description': 'Wheel Driver is not ready'},
#             {'name': 'V02', 'description': 'Navigation is not ready'},

# ]

# update_new_error = requests.post(update_new_map_url, json=json_map)


update_new_alarm_url = f'http://192.168.1.88:5000/alarm/create_alarm'

json_alarm = {'name': 'A01', 'vehicle_name': 'turtle'}
update_new_alarm = requests.post(update_new_alarm_url, json=json_alarm)
print(update_new_alarm)