# Copyright (c) 2025 Ronan Le Meillat - SCTG Development
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

import plistlib
import sys
import subprocess
import tempfile
import os

def extract_email_settings(file_path):
    """
    Extract IMAP and SMTP login parameters from a .mobileconfig file.

    This function reads a .mobileconfig file, which is a signed property list (plist) file
    used by Apple devices. It first extracts the plist content using openssl, then parses it
    to find the email account settings for both IMAP and SMTP.

    Parameters:
    file_path (str): The path to the .mobileconfig file.

    Returns:
    dict: A dictionary containing 'imap' and 'smtp' sub-dictionaries with the extracted settings.
    """
    try:
        # Create a temporary file for the extracted plist
        with tempfile.NamedTemporaryFile(delete=False, suffix='.plist') as temp_file:
            temp_plist_path = temp_file.name

        # Use openssl to extract the plist from the signed .mobileconfig file
        result = subprocess.run([
            'openssl', 'cms', '-verify', '-in', file_path, '-inform', 'DER', '-noverify', '-out', temp_plist_path
        ], capture_output=True, text=True)

        if result.returncode != 0:
            raise ValueError(f"Failed to extract plist: {result.stderr}")

        # Load the extracted plist data
        with open(temp_plist_path, 'rb') as f:
            plist_data = plistlib.load(f)

        # Clean up the temporary file
        os.unlink(temp_plist_path)

        # The plist is a dictionary, navigate to PayloadContent
        payload_content = plist_data.get('PayloadContent', [])
        if not payload_content:
            raise ValueError("PayloadContent not found.")

        # Assume the first item in PayloadContent is the email account
        email_account = payload_content[0]

        # Extract IMAP settings
        imap_settings = {
            'account_type': 'IMAP' if email_account.get('EmailAccountType') == 'EmailTypeIMAP' else 'Unknown',
            'email_address': email_account.get('EmailAddress'),
            'server_hostname': email_account.get('IncomingMailServerHostName'),
            'server_port': email_account.get('IncomingMailServerPortNumber'),
            'use_ssl': email_account.get('IncomingMailServerUseSSL', False),
            'username': email_account.get('IncomingMailServerUsername'),
            'authentication': email_account.get('IncomingMailServerAuthentication')
        }

        # Extract SMTP settings
        smtp_settings = {
            'server_hostname': email_account.get('OutgoingMailServerHostName'),
            'server_port': email_account.get('OutgoingMailServerPortNumber'),
            'use_ssl': email_account.get('OutgoingMailServerUseSSL', False),
            'username': email_account.get('OutgoingMailServerUsername'),
            'authentication': email_account.get('OutgoingMailServerAuthentication')
        }

        return {'imap': imap_settings, 'smtp': smtp_settings}

    except Exception as e:
        print(f"Error extracting email settings: {e}")
        return {}

if __name__ == "__main__":
    # Check if a file path is provided as a command-line argument
    if len(sys.argv) != 2:
        print("Usage: python3 extract_imap.py <path_to_mobileconfig_file>")
        sys.exit(1)

    file_path = sys.argv[1]
    settings = extract_email_settings(file_path)

    if settings['imap']:
        print("Extracted IMAP Settings:")
        for key, value in settings['imap'].items():
            print(f"{key}: {value}")
        print()
    
    if settings['smtp']:
        print("Extracted SMTP Settings:")
        for key, value in settings['smtp'].items():
            print(f"{key}: {value}")
    else:
        print("No email settings found.")