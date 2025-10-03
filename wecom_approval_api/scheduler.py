import schedule
import time
import json
import os
from datetime import datetime, timedelta, time as dt_time

# Assuming the script is run from the root of the project,
# or the wecom_approval_api directory is in the Python path.
from wecom_client import WeComClient

DATA_DIR = "data"

def fetch_and_save_daily_approvals():
    """
    Fetches all approval data from the previous day and saves it to a JSON file.
    This function is intended to be run daily by the scheduler.
    """
    job_start_time = datetime.now()
    print(f"[{job_start_time.strftime('%Y-%m-%d %H:%M:%S')}] Starting daily approval fetch job...")

    try:
        # 1. Calculate the time range for the previous day
        # The range is from 00:00:00 of the previous day to 23:59:59
        today = datetime.combine(datetime.now().date(), dt_time())
        yesterday = today - timedelta(days=1)
        start_time = int(yesterday.timestamp())
        end_time = int(today.timestamp()) - 1

        print(f"Fetching data for period: {yesterday.strftime('%Y-%m-%d')} ({start_time} to {end_time})")

        # 2. Initialize WeCom client
        # This requires WECOM_CORPID and WECOM_CORPSECRET to be set as environment variables.
        client = WeComClient()

        # 3. Get list of approval numbers for the period
        print("Fetching approval list...")
        sp_no_list = client.get_approval_list(start_time, end_time)
        print(f"Found {len(sp_no_list)} approvals.")

        if not sp_no_list:
            print("No new approvals found for the period. Job finished.")
            return

        # 4. Get details for each approval
        all_details = []
        total = len(sp_no_list)
        for i, sp_no in enumerate(sp_no_list):
            print(f"Fetching detail for sp_no: {sp_no} ({i+1}/{total})...")
            try:
                detail = client.get_approval_detail(sp_no)
                all_details.append(detail)
            except Exception as e:
                print(f"Could not fetch detail for {sp_no}: {e}")
            # Add a small delay to avoid hitting API rate limits
            time.sleep(0.2)

        # 5. Save the collected data to a JSON file
        if not os.path.exists(DATA_DIR):
            os.makedirs(DATA_DIR)

        file_date = yesterday.strftime('%Y-%m-%d')
        filename = os.path.join(DATA_DIR, f"approvals_{file_date}.json")

        print(f"Saving {len(all_details)} approval details to {filename}...")
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(all_details, f, ensure_ascii=False, indent=4)

        job_end_time = datetime.now()
        print(f"[{job_end_time.strftime('%Y-%m-%d %H:%M:%S')}] Daily approval fetch job completed successfully.")

    except Exception as e:
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] An error occurred during the job: {e}")


# Schedule the job to run every day at 1:00 AM.
schedule.every().day.at("01:00").do(fetch_and_save_daily_approvals)

if __name__ == '__main__':
    print("Scheduler started. Waiting for the scheduled job to run at 01:00 daily.")
    print("To test immediately, you would need to set the WECOM_CORPID and WECOM_CORPSECRET environment variables and then run this script.")

    # You can uncomment the line below for immediate testing.
    # fetch_and_save_daily_approvals()

    while True:
        schedule.run_pending()
        time.sleep(1)