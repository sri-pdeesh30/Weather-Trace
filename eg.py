import json

sample={
    'city': 'Chennai',
    'latitude': 13.08,
    'longitude': 80.27,
}

with open("raw_data/sample.json", "w") as file:
    json.dump(sample, file, indent=4)

    