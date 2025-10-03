# Client for interacting with WeCom API
import os
import time
import requests

class WeComClient:
    """
    A client for interacting with the WeCom (Enterprise WeChat) API,
    specifically for fetching approval data.
    """
    BASE_URL = "https://qyapi.weixin.qq.com/cgi-bin"

    def __init__(self):
        """
        Initializes the client.
        Reads corpid and corpsecret from environment variables.
        """
        self.corpid = os.getenv("WECOM_CORPID")
        self.corpsecret = os.getenv("WECOM_CORPSECRET")
        if not self.corpid or not self.corpsecret:
            raise ValueError("WECOM_CORPID and WECOM_CORPSECRET environment variables must be set.")

        self._access_token = None
        self._token_expiry_time = 0

    def get_access_token(self):
        """
        Fetches a new access token from the WeCom API if the current one is invalid or expired.
        Caches the token to avoid unnecessary API calls.
        """
        if self._access_token and time.time() < self._token_expiry_time:
            return self._access_token

        url = f"{self.BASE_URL}/gettoken"
        params = {
            "corpid": self.corpid,
            "corpsecret": self.corpsecret,
        }
        try:
            response = requests.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            if data.get("errcode") == 0:
                self._access_token = data["access_token"]
                # Set expiry time to be slightly less than the actual expiry time to be safe
                self._token_expiry_time = time.time() + data["expires_in"] - 60
                return self._access_token
            else:
                raise Exception(f"Failed to get access token: {data['errmsg']}")
        except requests.RequestException as e:
            raise Exception(f"Request failed: {e}")

    def get_approval_list(self, start_time, end_time):
        """
        Fetches a list of approval numbers (sp_no) within a specified time range.
        Handles pagination to retrieve all records.

        :param start_time: The start of the time range (Unix timestamp).
        :param end_time: The end of the time range (Unix timestamp).
        :return: A list of approval numbers (sp_no).
        """
        token = self.get_access_token()
        url = f"{self.BASE_URL}/oa/getapprovalinfo?access_token={token}"

        all_sp_no_list = []
        cursor = 0

        while True:
            payload = {
                "starttime": str(start_time),
                "endtime": str(end_time),
                "cursor": cursor,
                "size": 100
            }
            try:
                response = requests.post(url, json=payload)
                response.raise_for_status()
                data = response.json()

                if data.get("errcode") == 0:
                    sp_no_list = data.get("sp_no_list", [])
                    all_sp_no_list.extend(sp_no_list)

                    # Check for next page
                    if "next_cursor" in data and data["next_cursor"] != cursor:
                        cursor = data["next_cursor"]
                    else:
                        # No more pages
                        break
                else:
                    raise Exception(f"Error fetching approval list: {data['errmsg']}")
            except requests.RequestException as e:
                raise Exception(f"Request failed: {e}")

        return all_sp_no_list

    def get_approval_detail(self, sp_no):
        """
        Fetches the detailed information for a single approval request.

        :param sp_no: The approval number.
        :return: A dictionary containing the approval details.
        """
        token = self.get_access_token()
        url = f"{self.BASE_URL}/oa/getapprovaldetail?access_token={token}"
        payload = {"sp_no": sp_no}

        try:
            response = requests.post(url, json=payload)
            response.raise_for_status()
            data = response.json()
            if data.get("errcode") == 0:
                return data.get("info", {})
            else:
                raise Exception(f"Error fetching approval detail for {sp_no}: {data['errmsg']}")
        except requests.RequestException as e:
            raise Exception(f"Request failed: {e}")