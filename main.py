import os
import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.firefox.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import NoSuchElementException, TimeoutException
import time
import ui
import re
# --- Configuration ---
FIREFOX_DRIVER_PATH = r"C:\Users\RYCOM10818\Downloads\Compressed\geckodriver.exe"
PERFUME_XLSX_PATH = r"D:\Py Projects\DAY 51\Data\perfume_data.xlsx"
NOTIFICATION_URL = "https://atrramin.ir/notification"
MAX_PAGES = 100 
LOGIN_PHONE_NUMBER = "User"
LOGIN_PASSWORD = ""
# --- UI Instance ---

ui_instance = ui.UI()
search_subject = ui_instance.start()

# --- Selenium Setup ---
service = Service(executable_path=FIREFOX_DRIVER_PATH)
browser = webdriver.Firefox(service=service)
wait = WebDriverWait(browser, 20) # Increased wait time for robustness

# --- Site Login ---
browser.get("https://atrramin.ir/login/code")

wait.until(EC.presence_of_element_located((By.ID,"mobile_number")))
phone = browser.find_element(By.ID,"mobile_number")
phone.send_keys(LOGIN_PHONE_NUMBER)
submit = browser.find_element(By.XPATH,"/html/body/div[4]/div[1]/div/div/div/div[1]/div/form/div[2]/div/button")
submit.click()
wait.until(EC.presence_of_element_located((By.ID,"activation_code")))
password = browser.find_element(By.ID,"")
password.send_keys(LOGIN_PASSWORD)
submit = browser.find_element(By.XPATH,"/html/body/div[4]/div[1]/div/div/div/div[1]/div/form/div[2]/div/button")
submit.click()
time.sleep(1)
# --- UTILS ---

def get_all_matching_notification_links(text):
    product_urls = []
    try:
        wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "div.box-notification")))
        boxes = browser.find_elements(By.CSS_SELECTOR, "div.box-notification")
        print(f"Found {len(boxes)} notification boxes on the page.")

        for idx, box in enumerate(boxes, start=1):
            try:
                desc_span = box.find_element(By.CSS_SELECTOR, ".notification-description")
                desc_text = desc_span.text.strip()

                if text in desc_text:
                    product_link_element = box.find_element(By.CSS_SELECTOR, "a[href*='/product/']")
                    product_urls.append(product_link_element.get_attribute("href"))
                    print(f"➡ Match #{idx}: Found keyword '{text}' in: '{desc_text[:60]}...' - Link captured.")

            except NoSuchElementException:
                print(f"⚠️ Warning: Could not find description or link in box {idx}. Skipping.")
            except Exception as e:
                print(f"⚠️ An unexpected error occurred processing box {idx}: {e}. Skipping.")
                continue # Try next box

        if not product_urls:
            print("🚫 No clickable product links with the keyword found on this page.")
        return product_urls

    except TimeoutException:
        print("⚠️ Timed out waiting for notification boxes to load.")
        return []
    except Exception as e:
        print(f"❌ An error occurred during get_all_matching_notification_links: {e}")
        return []


def extract_perfume_details(browser_instance):
    """Extract perfume details from the currently active tab in the given browser instance."""
    data = {}
    try:
        data["perfume_url"] = browser_instance.current_url
        product_name_element = wait.until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "h1.fa-title-product"))
        )
        data["perfume_name"] = product_name_element.text.strip()
        print(f"📦 Getting data for: {data['perfume_name']}")

        try:
            wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "#product-price-after-discount")))
            price_str = browser.execute_script("return document.querySelector('#product-price-after-discount')?.textContent.trim();")
            price_str = re.sub(r"[^\d]", "", price_str)
            if price_str:
                data["perfume_price"] = int(price_str)

            else:
                print("⚠️ Price text empty even though element found.")
                data["perfume_price"] = ""
        except Exception as e:
            print(f"⚠️ Error getting price: {e}")
            data["perfume_price"] = ""

        details_blocks = browser_instance.find_elements(By.CSS_SELECTOR, ".product-details")
        for block in details_blocks:
            try:
                title_elem = block.find_element(By.CSS_SELECTOR, ".section-title")
                value_elem = block.find_element(By.CSS_SELECTOR, ".section-value")
                wait.until(EC.visibility_of(title_elem))
                wait.until(EC.visibility_of(value_elem))
                title = title_elem.text.strip()
                value_text = value_elem.text.strip()

                if "برند" in title: data["perfume_brand"] = value_text
                elif "طبع" in title: data["perfume_essence"] = value_text
                elif "مناسب فصل" in title: data["perfume_season"] = value_text
                elif "غلظت" in title: data["perfume_concentration"] = value_text
                elif "جنسیت" in title: data["perfume_sexuality"] = value_text
                elif "گروه بویایی" in title: data["perfume_main_ingredient"] = value_text
            except (NoSuchElementException, TimeoutException):
                continue
            except Exception as e:
                print(f"⚠️ Error processing details block: {e}")
                continue

        compliments, duration = [], []
        try:
            wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "p.comment-text")))
            comments_elements = browser_instance.find_elements(By.CSS_SELECTOR, "p.comment-text")
            for comment_element in comments_elements:
                try:
                    wait.until(EC.visibility_of(comment_element))
                    txt = comment_element.text.strip()
                    if "بازخورد" in txt: compliments.append(txt)
                    if "ماندگاری" in txt: duration.append(txt)
                except (NoSuchElementException, TimeoutException):
                    continue
                except Exception as e:
                    print(f"⚠️ Error processing comment element: {e}")
                    continue
            data["perfume_comments_about_compliments"] = compliments
            data["perfume_comments_about_duration"] = duration
        except (TimeoutException, NoSuchElementException):
            print("⚠️ No comments found or loaded.")
            data["perfume_comments_about_compliments"] = []
            data["perfume_comments_about_duration"] = []
        except Exception as e:
            print(f"❌ Unexpected error processing comments: {e}")
            data["perfume_comments_about_compliments"] = []
            data["perfume_comments_about_duration"] = []

    except TimeoutException:
        print("❌ Timeout error: Product details page did not load correctly.")
        return {"perfume_name": "Error: Timeout", "perfume_url": browser_instance.current_url}
    except Exception as e:
        print(f"❌ An unexpected error occurred during extract_perfume_details: {e}")
        return {"perfume_name": "Error: Extraction Failed", "perfume_url": browser_instance.current_url}
    return data

def save_to_excel(new_row):
    """Append or update perfume data in Excel file (creates or fixes columns if missing)."""
    os.makedirs(os.path.dirname(PERFUME_XLSX_PATH), exist_ok=True)
    required_cols = list(new_row.keys())
    if "perfume_mentioned" not in required_cols:
        required_cols.append("perfume_mentioned")
    if "perfume_name" not in required_cols:
        required_cols.append("perfume_name")

    df = pd.DataFrame()
    if os.path.exists(PERFUME_XLSX_PATH):
        try:
            df = pd.read_excel(PERFUME_XLSX_PATH)
            print("✅ Loaded existing Excel file.")
        except Exception as e:
            print(f"⚠️ Could not read existing Excel file: {e}. Creating a new one.")
    else:
        print("🧾 Excel file not found, creating a new one.")

    for col in required_cols:
        if col not in df.columns:
            df[col] = None
            print(f"➕ Added missing column: '{col}'")

    if df.empty:
        for col in required_cols:
            if col not in df.columns:
                df[col] = None
        print("ℹ️ Excel file is empty or newly created. Initializing columns.")

    perfume_name = new_row.get("perfume_name", "").strip()
    
    if perfume_name.startswith("Error:"):
        print(f"Skipping save/update for error entry: {perfume_name}")
        if perfume_name and "perfume_name" in df.columns:
            if not df[df["perfume_name"] == perfume_name].empty:
                 print(f"Entry '{perfume_name}' already exists. Skipping duplicate.")
                 return
            else:
                new_row["perfume_mentioned"] = 0
                temp_df = pd.DataFrame([new_row]).reindex(columns=df.columns, fill_value=None)
                df = pd.concat([df, temp_df], ignore_index=True)
                print(f"💾 Saved error entry: '{perfume_name}'")
        elif perfume_name:
             print(f"⚠️ Cannot save error entry '{perfume_name}'. 'perfume_name' column is missing in Excel.")
        return

    if perfume_name and "perfume_name" in df.columns:
        if perfume_name in df["perfume_name"].values:
            try:
                idx = df.index[df["perfume_name"] == perfume_name][0]
                current_mentions = df.loc[idx, "perfume_mentioned"]
                df.loc[idx, "perfume_mentioned"] = (current_mentions + 1) if pd.notna(current_mentions) else 1
                print(f"🔁 Updated mention count for '{perfume_name}'. New count: {df.loc[idx, 'perfume_mentioned']}")
            except IndexError:
                print(f"⚠️ Error finding index for '{perfume_name}' during update.")
                new_row["perfume_mentioned"] = 1
                temp_df = pd.DataFrame([new_row]).reindex(columns=df.columns, fill_value=None)
                df = pd.concat([df, temp_df], ignore_index=True)
                print(f"💾 Saved new perfume (fallback): '{perfume_name}'")
        else:
            new_row["perfume_mentioned"] = 1
            temp_df = pd.DataFrame([new_row]).reindex(columns=df.columns, fill_value=None)
            df = pd.concat([df, temp_df], ignore_index=True)
            print(f"💾 Saved new perfume: '{perfume_name}'")
    elif perfume_name:
        print(f"⚠️ Cannot process '{perfume_name}'. 'perfume_name' column is missing or invalid in Excel.")
    else:
        print("⚠️ Could not save row: Invalid or missing perfume name.")

    try:
        df.to_excel(PERFUME_XLSX_PATH, index=False)
    except Exception as e:
        print(f"❌ Failed to save Excel file: {e}")


# --- MAIN LOOP ---
page = 1
browser.get(NOTIFICATION_URL)
original_window_handle = browser.current_window_handle
opened_tabs_handles = [] 

try:
    while page <= MAX_PAGES:
        print(f"\n--- Processing Page {page} ---")
        
        if browser.current_window_handle != original_window_handle:
            print("⚠️ Switched away from original notification tab unexpectedly. Switching back.")
            browser.switch_to.window(original_window_handle)
            time.sleep(1) 

        matching_notification_urls = get_all_matching_notification_links(search_subject)
        
        if not matching_notification_urls:
            print("No relevant notifications found on this page.")
        else:
            print(f"Found {len(matching_notification_urls)} notifications to process on Page {page}.")
            
            for url in matching_notification_urls:
                try:
                    browser.execute_script("window.open(arguments[0], '_blank');", url)
                    print(f"🔗 Opened link in new tab: {url}")
                    time.sleep(0.5)
                except Exception as e:
                    print(f"❌ Error opening URL {url} in new tab: {e}")
            
            all_handles = browser.window_handles
            
            for handle in all_handles:
                if handle != original_window_handle and handle not in opened_tabs_handles:
                    opened_tabs_handles.append(handle)
            
            print(f"Total opened tabs for scraping: {len(opened_tabs_handles)}")

        # --- Move to the next page immediately ---
        next_page_num = page + 1
        next_page_url = f"{NOTIFICATION_URL}?page={next_page_num}"
        print(f"Attempting to navigate to next page: {next_page_url}")
        
        browser.get(next_page_url)
        
        try:
            wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "div.box-notification")))
            current_url_after_nav = browser.current_url
            
            if f"?page={next_page_num}" in current_url_after_nav or current_url_after_nav.endswith(f"/page={next_page_num}"):
                 print(f"✅ Successfully navigated to page {next_page_num}.")
                 page = next_page_num
                 time.sleep(2) 
            else:
                print(f"⚠️ Navigation to page {next_page_num} did not result in the expected URL. Current URL: {current_url_after_nav}")
                print("Assuming this is the last page or an issue occurred. Stopping pagination.")
                break 
        except TimeoutException:
            print(f"⚠️ Timed out waiting for page {next_page_num} to load. Assuming end of pagination.")
            break 
        except Exception as e:
            print(f"❌ An error occurred during pagination to page {next_page_num}: {e}. Assuming end of pagination.")
            break 
        
        if opened_tabs_handles:
            print(f"\n--- Processing {len(opened_tabs_handles)} opened tabs ---")
            current_notification_handle_after_pagination = browser.current_window_handle
            
            handles_to_process = list(opened_tabs_handles) 
            opened_tabs_handles.clear() 

            for handle in handles_to_process:
                try:
                    browser.switch_to.window(handle)
                    print(f"✅ Switched to tab: {handle}")
                    
                    perfume_data = extract_perfume_details(browser)
                    save_to_excel(perfume_data)
                    
                    browser.close()
                    print(f"✅ Closed tab: {handle}")
                    time.sleep(1) 

                except TimeoutException:
                    print(f"❌ Timeout: Product page did not load correctly for tab {handle}.")
                    try:
                        browser.close()
                        print(f"✅ Closed problematic tab: {handle}")
                    except Exception as close_err:
                        print(f"⚠️ Could not close problematic tab {handle}: {close_err}")
                    time.sleep(1)
                except Exception as e:
                    print(f"❌ An error occurred processing tab {handle}: {e}")
                    try:
                        browser.close()
                        print(f"✅ Closed tab after error: {handle}")
                    except Exception as close_err:
                        print(f"⚠️ Could not close tab {handle} after error: {close_err}")
                    time.sleep(1)
            
            browser.switch_to.window(current_notification_handle_after_pagination)
            print("✅ Returned to the main notification tab.")

    # --- Final check after loop exits ---
    if opened_tabs_handles:
        print(f"\n--- Processing remaining {len(opened_tabs_handles)} opened tabs after loop exit ---")
        current_notification_handle_after_pagination = browser.current_window_handle
        
        handles_to_process = list(opened_tabs_handles)
        opened_tabs_handles.clear()

        for handle in handles_to_process:
            try:
                browser.switch_to.window(handle)
                print(f"✅ Switched to tab: {handle}")
                
                perfume_data = extract_perfume_details(browser)
                save_to_excel(perfume_data)
                
                browser.close()
                print(f"✅ Closed tab: {handle}")
                time.sleep(1)

            except TimeoutException:
                print(f"❌ Timeout: Product page did not load correctly for tab {handle}.")
                try:
                    browser.close()
                    print(f"✅ Closed problematic tab: {handle}")
                except Exception as close_err:
                    print(f"⚠️ Could not close problematic tab {handle}: {close_err}")
                time.sleep(1)
            except Exception as e:
                print(f"❌ An error occurred processing tab {handle}: {e}")
                try:
                    browser.close()
                    print(f"✅ Closed tab after error: {handle}")
                except Exception as close_err:
                    print(f"⚠️ Could not close tab {handle} after error: {close_err}")
                time.sleep(1)
        
        browser.switch_to.window(current_notification_handle_after_pagination)
        print("✅ Returned to the main notification tab.")


except Exception as e:
    print(f"❌ An critical error occurred during the main loop: {e}")
finally:
    browser.quit()
    print("\n🎯 Browser closed. Script finished.")
