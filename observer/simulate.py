#!/usr/bin/env python3
import argparse
from observer.client import submit_observation

def main() -> None:
    parser = argparse.ArgumentParser(description="Send one synthetic encrypted observer report.")
    parser.add_argument("--base-url", default="http://localhost:8000")
    parser.add_argument("--device-id", required=True)
    parser.add_argument("--latitude", type=float, required=True)
    parser.add_argument("--longitude", type=float, required=True)
    parser.add_argument("--accuracy", type=float, default=25.0)
    args = parser.parse_args()
    if not -90 <= args.latitude <= 90 or not -180 <= args.longitude <= 180:
        parser.error("latitude/longitude are outside valid ranges")
    result = submit_observation(
        args.base_url, args.device_id, args.latitude, args.longitude, args.accuracy, "synthetic"
    )
    print(f"Accepted encrypted observation: {result['reportId']}")

if __name__ == "__main__":
    main()
