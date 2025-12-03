import roslibpy

# Connect to the rosbridge WebSocket server (assuming it's running on localhost:9090)
client = roslibpy.Ros(host='localhost', port=9090)

# Wait for connection to be established
client.run()

# Publish a message to a topic
talker = roslibpy.Topic(client, '/chatter', 'std_msgs/String')
talker.publish(roslibpy.Message({'data': 'Hello from Python client!'}))
print('Message published!')

# Subscribe to a topic
listener = roslibpy.Topic(client, '/chatter', 'std_msgs/String')
listener.subscribe(lambda message: print('Received message on /chatter: ', message['data']))

# Call a service (e.g., save a map)
service = roslibpy.Service(client, '/map_saver/save_map', 'nav2_msgs/SaveMap')
request = roslibpy.ServiceRequest({
    'map_topic': 'map',
    'map_url': 'my_map',
    'image_format': 'pgm',
    'map_mode': 'trinary',
    'free_thresh': 0.25,
    'occupied_thresh': 0.65
})
result = service.call(request)
print('Map saved:', result)

# Close connection
client.terminate()
