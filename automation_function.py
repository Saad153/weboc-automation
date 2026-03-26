import time
from pathlib import Path
from datetime import datetime, timedelta
from selenium.webdriver.common.by import By

from util import Handywrapper 
from webdriver_manager.chrome import ChromeDriverManager
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
import sys
import pandas as pd
import os  # ✅ ADDED THIS IMPORT

# ---------------- GET EXE OR SCRIPT DIRECTORY ----------------
def get_app_directory():
    if getattr(sys, 'frozen', False):
        return Path(sys.executable).parent
    else:
        return Path(__file__).parent


# ---------------- OPTIMIZED DRIVER SETUP ----------------
def setup_driver():
    chrome_options = Options()
    chrome_options.add_argument("--start-maximized")
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_argument("--disable-extensions")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--remote-allow-origins=*")
    # SPEED OPTIMIZATIONS
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--disable-software-rasterizer")
    chrome_options.add_experimental_option('useAutomationExtension', False)
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation", "enable-logging"])
    chrome_options.add_experimental_option(
        "prefs", {
            "profile.default_content_setting_values.notifications": 2,
            "profile.default_content_setting_values.images": 2,  # DISABLE IMAGES
        }
    )

    # ✅ FIX: Set environment variables for webdriver-manager to work in EXE
    os.environ['WDM_LOCAL'] = '1'
    os.environ['WDM_LOG'] = '0'
    
    try:
        service = Service(ChromeDriverManager().install())
    except Exception as e:
        print(f"⚠️ ChromeDriver installation error: {e}")
        # Fallback: Try without explicit service
        try:
            driver = webdriver.Chrome(options=chrome_options)
            hw = Handywrapper(driver)
            return driver, hw
        except Exception as e2:
            print(f"❌ Failed to start Chrome: {e2}")
            raise
    
    driver = webdriver.Chrome(service=service, options=chrome_options)
    driver.set_page_load_timeout(20)
    hw = Handywrapper(driver)
    return driver, hw


# ---------------- OPTIMIZED HELPER FUNCTIONS ----------------
def switch_to_new_window(driver, old_handles, timeout=5):
    """Reduced timeout 10s → 5s"""
    WebDriverWait(driver, timeout).until(lambda d: len(d.window_handles) > len(old_handles))
    new_handle = (set(driver.window_handles) - set(old_handles)).pop()
    driver.switch_to.window(new_handle)
    return new_handle


def safe_click_js(hw, by, selector, retries=3, delay=0.2):
    """Reduced retries 5→3, delay 1s→0.2s"""
    for attempt in range(retries):
        try:
            elem = hw.find_element(by, selector)
            hw.driver.execute_script("arguments[0].click();", elem)
            return True
        except:
            if attempt < retries - 1:
                time.sleep(delay)
    return False


def safe_float_conversion(text, default=0):
    """Safely convert text to float, handling empty strings and whitespace."""
    if not text:
        return default
    text = text.strip()
    if not text:
        return default
    try:
        return float(text.replace(",", ""))
    except ValueError:
        return default


def fast_get_text(hw, by, selector):
    """Fast text extraction - single attempt"""
    try:
        elem = hw.find_element(by, selector)
        return elem.text.strip() if elem.text else ""
    except:
        return ""


# ---------------- FIXED PAGINATION HELPER FUNCTIONS ----------------
def get_current_page_number(hw):
    """Get the current active page number from pagination"""
    try:
        page_text = hw.find_element(By.ID, "ctl00_ContentPlaceHolder2_ctrlPageRender_lblPageDetails").text
        # Extract "Page X of Y" => X
        current_page = int(page_text.split()[1])
        return current_page
    except:
        return 1


def has_next_page(hw):
    """Check if next page button is available"""
    try:
        # Check for next button using the actual control name
        next_btn = hw.find_element(By.XPATH, "//input[@name='ctl00$ContentPlaceHolder2$ctrlPageRender$imgbtnNext']")
        # Check if button is enabled (not disabled)
        if next_btn.get_attribute("disabled"):
            return False
        return True
    except:
        return False


def click_next_page(hw):
    """Click the next page button"""
    try:
        next_btn = hw.find_element(By.XPATH, "//input[@name='ctl00$ContentPlaceHolder2$ctrlPageRender$imgbtnNext']")
        hw.driver.execute_script("arguments[0].scrollIntoView(true);", next_btn)
        hw.driver.execute_script("arguments[0].click();", next_btn)
        time.sleep(2)  # Wait for page to load
        return True
    except:
        return False


def click_previous_page(hw):
    """Click the previous page button"""
    try:
        prev_btn = hw.find_element(By.XPATH, "//input[@name='ctl00$ContentPlaceHolder2$ctrlPageRender$imgbtnPrevious']")
        hw.driver.execute_script("arguments[0].scrollIntoView(true);", prev_btn)
        hw.driver.execute_script("arguments[0].click();", prev_btn)
        time.sleep(2)
        return True
    except:
        return False


def find_date_on_page(hw, target_date):
    """Check if target date exists on current page"""
    try:
        # Search for GD numbers containing the target date
        gd_xpath = f"//tr[contains(@class,'Grid')]/td[contains(.,'{target_date}')]"
        gd_elements = hw.find_elements(By.XPATH, gd_xpath)
        
        if gd_elements:
            print(f"   ✓ Found target date: {target_date}")
            return True
        
        return False
    except Exception as e:
        print(f"   ⚠️ Error checking for date: {e}")
        return False


def navigate_to_date(hw, target_date, max_pages=50):
    """Navigate through pages until we find the target date"""
    print(f"\n🔍 Searching for date: {target_date}")
    
    for page_num in range(1, max_pages + 1):
        current_page = get_current_page_number(hw)
        print(f"   📄 Checking page {current_page}...")
        
        if find_date_on_page(hw, target_date):
            print(f"   ✅ Found date on page {current_page}!")
            return True
        
        # Try next page
        if has_next_page(hw):
            print(f"   ➡️ Date not found, moving to next page...")
            if not click_next_page(hw):
                print(f"   ❌ Failed to navigate to next page")
                return False
        else:
            print(f"   ⚠️ No more pages - date {target_date} not found")
            return False
    
    print(f"   ⚠️ Reached max pages ({max_pages}) without finding date")
    return False


# ---------------- EXPORT TO EXCEL ----------------
def export_to_excel(rows):
    if not rows:
        print("No rows to export.")
        return

    app_dir = get_app_directory()
    export_dir = app_dir / "exports"
    export_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = export_dir / f"weboc_export_{timestamp}.xlsx"

    df = pd.DataFrame(rows)

    try:
        df.to_excel(output_file, index=False, sheet_name="Weboc Data")
        print(f"✅ Exported to Excel: {output_file}")
    except PermissionError:
        print(f"❌ Permission denied: Close the file if it is open")


def build_excel_rows(gd_header, item_details, non_duty_paid_rows):
    """Build rows without any separators"""
    rows = []
    if not non_duty_paid_rows:
        rows.append({**gd_header, **item_details})
        return rows
    for ndp in non_duty_paid_rows:
        rows.append({**gd_header, **item_details, **ndp})
    return rows


# ---------------- OPTIMIZED INPUT GOODS SCRAPING ----------------
def scrape_input_goods_by_ratio(driver, hw, export_gd_number, ratio, current_windows, row_index):
    input_goods_data = {}
    
    try:
        export_gd_link_xpath = f"//table[@id='GDItemDetailViewUc1_dgNonDutyPaidItems']/tbody/tr[{row_index}]/td[8]/a"
        old_handles = driver.window_handles.copy()
        
        # Quick click
        try:
            elem = hw.find_element(By.XPATH, export_gd_link_xpath)
            hw.driver.execute_script("arguments[0].click();", elem)
            time.sleep(0.2)
        except:
            if not safe_click_js(hw, By.XPATH, export_gd_link_xpath):
                return input_goods_data
        
        # Quick wait for new window
        max_wait = 1.5
        waited = 0
        while len(driver.window_handles) <= len(old_handles) and waited < max_wait:
            time.sleep(0.15)
            waited += 0.15
        
        if len(driver.window_handles) <= len(old_handles):
            return input_goods_data
        
        try:
            sub_window_3 = switch_to_new_window(driver, old_handles, timeout=3)
        except:
            return input_goods_data
        
        time.sleep(0.2)
        
        # Get all input table rows AT ONCE
        input_table_rows = hw.find_elements(By.XPATH, "//td[contains(text(),'Per Unit Requirement')]/ancestor::table//tr[position()>1]")
        if not input_table_rows:
            input_table_rows = hw.find_elements(By.XPATH, "//table[.//td[contains(text(),'Per Unit Requirement')]]//tr[position()>1]")
        
        if not input_table_rows:
            driver.close()
            driver.switch_to.window(current_windows[-1])
            return input_goods_data
        
        # Process rows using direct element access
        for row in input_table_rows:
            try:
                cells = row.find_elements(By.TAG_NAME, "td")
                if len(cells) != 13:
                    continue
                
                per_unit_req_text = cells[6].text.strip()
                if not per_unit_req_text or per_unit_req_text == "Per Unit Requirement":
                    continue
                
                per_unit_req = safe_float_conversion(per_unit_req_text)
                if per_unit_req == 0:
                    continue
                
                if abs(per_unit_req - ratio) < 0.0001:
                    # FOUND MATCH
                    input_goods_data = {
                        "Input Serial": cells[0].text.strip(),
                        "Input HS Code": cells[2].text.strip(),
                        "Input Tariff Description": cells[3].text.strip(),
                        "Input UOM": cells[4].text.strip(),
                        "Input Item Description": cells[5].text.strip(),
                        "Input Per Unit Requirement": cells[6].text.strip(),
                        "Input Per Unit Requirement (KG)": cells[8].text.strip(),
                        "Input Wastage": cells[10].text.strip(),
                        "Input Wastage (KG)": cells[11].text.strip(),
                        "Input Category": cells[12].text.strip(),
                    }
                    break
            except:
                continue
        
        driver.close()
        driver.switch_to.window(current_windows[-1])
        
    except Exception as e:
        try:
            if len(driver.window_handles) > len(current_windows):
                driver.close()
            driver.switch_to.window(current_windows[-1])
        except:
            pass
    
    return input_goods_data


# ---------------- OPTIMIZED MAIN SCRAPER FUNCTION ----------------
def start_scraping(username, password, start_date, end_date, progress_callback=None):
    driver, hw = setup_driver()
    all_rows = []
    original_window = driver.current_window_handle

    start_dt = datetime.strptime(start_date, "%Y-%m-%d")
    end_dt = datetime.strptime(end_date, "%Y-%m-%d")

    try:
        MAX_LOGIN_ATTEMPTS = 5
        attempt = 0
        logged_in = False

        while attempt < MAX_LOGIN_ATTEMPTS and not logged_in:
            attempt += 1
            try:
                driver.get("https://weboc.gov.pk/")
                hw.wait_explicitly(By.ID, "txtLogin")
                hw.find_element(By.ID, "txtLogin").send_keys(username)
                hw.find_element(By.ID, "txtPassword").send_keys(password)
                hw.Click_element(By.ID, "imgbtnLogin")
                hw.wait_explicitly(By.XPATH, "//a[.='Goods Declaration']")
                logged_in = True
                print(f"✅ Login successful on attempt {attempt}")
            except Exception as e:
                print(f"❌ Login attempt {attempt} failed: {e}")
                time.sleep(1)

        if not logged_in:
            print("❌ Failed to login after multiple attempts. Exiting...")
            return

        hw.Click_element(By.XPATH, "//a[.='Goods Declaration']")
        hw.wait_explicitly(By.XPATH, "//a[contains(@href,'ExportSubmit')]")
        hw.Click_element(By.XPATH, "//a[contains(@href,'ExportSubmit')]")
        hw.wait_explicitly(By.XPATH, "//td[.='GD No']")

        # ---------------- PROCESS DATE RANGE ----------------
        start_date_str = start_dt.strftime("%d-%m-%Y")
        print(f"\n{'='*60}")
        print(f"Looking for START DATE: {start_date_str}")
        print(f"{'='*60}")
        
        if not navigate_to_date(hw, start_date_str):
            print(f"❌ Could not find start date {start_date_str}. Exiting...")
            return
        
        print(f"\n{'='*60}")
        print(f"Starting scraping from {start_date_str} to {end_dt.strftime('%d-%m-%Y')}")
        print(f"{'='*60}")
        
        total_records_scraped = 0
        page_num = get_current_page_number(hw)
        should_continue = True
        MAX_PAGES = 100
        
        while should_continue and page_num <= MAX_PAGES:
            print(f"\n   📄 Processing page {page_num}")
            if progress_callback:
                progress_callback(f"Page {page_num} - {total_records_scraped} records")
            
            # Get count first, then query by index to avoid stale elements
            grid_rows_count_xpath = "//tr[contains(@class,'Grid')][.//a[.='View']]"
            num_records_on_page = len(hw.find_elements(By.XPATH, grid_rows_count_xpath))
            
            if num_records_on_page == 0:
                print(f"   ⚠️ No view elements found")
                break
            
            print(f"   ✓ Found {num_records_on_page} records")

            # Use index-based selection instead of iterating over stored elements
            for idx in range(1, num_records_on_page + 1):
                try:
                    # Re-query the element fresh each time to avoid stale reference
                    row_xpath = f"({grid_rows_count_xpath})[{idx}]"
                    
                    # Get GD number from current row
                    gd_xpath = f"{row_xpath}/td[1]"
                    gd_number = hw.find_element_text(By.XPATH, gd_xpath)
                    
                    # Extract date from GD number (last 10 chars: DD-MM-YYYY)
                    if gd_number and len(gd_number) > 10:
                        record_date_str = gd_number[-10:]
                        try:
                            record_date = datetime.strptime(record_date_str, "%d-%m-%Y")
                            
                            if record_date < start_dt:
                                print(f"   🛑 Reached records before start date ({record_date_str}). Stopping.")
                                should_continue = False
                                break
                            
                            if record_date > end_dt:
                                print(f"   ⏭️  Skipping {gd_number} (after end date)")
                                continue
                        except:
                            pass
                    
                    print(f"   📝 Processing {idx}/{num_records_on_page}: {gd_number}...", end=" ")
                    
                    # Click view link - re-query fresh
                    view_link_xpath = f"{row_xpath}//a[.='View']"
                    clicked = safe_click_js(hw, By.XPATH, view_link_xpath)
                    if not clicked:
                        print("❌ Click failed")
                        continue
                    
                    time.sleep(0.2)

                    sub_window_1 = switch_to_new_window(driver, [original_window])
                    hw.wait_explicitly(By.ID, "GdImportViewUc1_txtGDNo")

                    # Fast extraction
                    gd_header = {
                        "GD No": fast_get_text(hw, By.ID, "GdImportViewUc1_txtGDNo"),
                        "Destination": fast_get_text(hw, By.ID, "GdImportViewUc1_txtDestinationCountry"),
                        "FOB Value": fast_get_text(hw, By.ID, "GdImportViewUc1_lblCFRValue"),
                        "Rebate Amount": fast_get_text(hw, By.ID, "GdImportViewUc1_txtRebateAmount"),
                        "Export Value": fast_get_text(hw, By.ID, "GdImportViewUc1_txtImpExpValue"),
                        "Exchange Rate": fast_get_text(hw, By.ID, "GdImportViewUc1_lblExchangeRate"),
                        "Bank Name": fast_get_text(hw, By.ID, "GdImportViewUc1_lblBankText"),
                        "No of Packages": fast_get_text(hw, By.XPATH, "//table[@id='GdImportViewUc1_dgPackages']//tr[@class='ItemStyle']/td[1]"),
                    }

                    total_records_scraped += 1
                    print(f"✓")

                    # Get all Details links
                    inner_elements = hw.find_elements(By.XPATH, "//table[@id='ItemsDetailsViewUc1_dgItems']//a[.='Details']")
                    num_details = len(inner_elements)

                    for inner_idx in range(1, num_details + 1):
                        # Re-query to avoid stale elements
                        detail_link_xpath = f"(//table[@id='ItemsDetailsViewUc1_dgItems']//a[.='Details'])[{inner_idx}]"
                        clicked = safe_click_js(hw, By.XPATH, detail_link_xpath)
                        if not clicked:
                            continue
                        
                        time.sleep(0.2)

                        sub_window_2 = switch_to_new_window(driver, [original_window, sub_window_1])
                        hw.wait_explicitly(By.ID, "GDItemDetailViewUc1_lblTotalValue")

                        qty_for_assessment_text = fast_get_text(hw, By.ID, "GDItemDetailViewUc1_lblQuantity")
                        qty_for_assessment = safe_float_conversion(qty_for_assessment_text, default=1)
                        
                        if qty_for_assessment == 0:
                            qty_for_assessment = 1
                            qty_for_assessment_text = ""

                        item_details = {
                            "HS Code": fast_get_text(hw, By.ID, "GDItemDetailViewUc1_lblHSCode"),
                            "Item Total Value": fast_get_text(hw, By.ID, "GDItemDetailViewUc1_lblTotalValue"),
                            "Custom Value": fast_get_text(hw, By.ID, "GDItemDetailViewUc1_lblImportValue"),
                            "Qty for Assessment": qty_for_assessment_text,
                        }

                        non_duty_paid_rows = []
                        # Get all NDP rows at once
                        ndp_table_rows = hw.find_elements(By.XPATH, "//table[@id='GDItemDetailViewUc1_dgNonDutyPaidItems']/tbody/tr[position()>1]")
                        
                        for r_idx, ndp_row in enumerate(ndp_table_rows, start=2):
                            try:
                                cells = ndp_row.find_elements(By.TAG_NAME, "td")
                                if len(cells) < 8:
                                    continue
                                
                                HS_code_ndp = cells[1].text.strip()
                                Quantity_text = cells[2].text.strip()
                                tota_value_ndp = cells[4].text.strip()
                                Export_value_ndp = cells[5].text.strip()
                                Import_GD_Machine_Number_ndp = cells[6].text.strip()
                                Export_GD_Number_ndp = cells[7].text.strip()
                                
                                # ✅ FIX: Skip rows with empty critical fields (header/footer rows)
                                if not HS_code_ndp or not Export_GD_Number_ndp:
                                    continue
                                
                                ndp_quantity = safe_float_conversion(Quantity_text, default=0)
                                ratio_value = ndp_quantity / qty_for_assessment if qty_for_assessment > 0 else 0
                                ratio_str = ('%.4f' % ratio_value).rstrip('0').rstrip('.') if ratio_value != 0 else '0'

                                input_goods_data = {}
                                if Export_GD_Number_ndp and ratio_value > 0:
                                    current_windows = [original_window, sub_window_1, sub_window_2]
                                    input_goods_data = scrape_input_goods_by_ratio(driver, hw, Export_GD_Number_ndp, ratio_value, current_windows, r_idx)
                                
                                ndp_row_data = {
                                    "NDP HS Code": HS_code_ndp,
                                    "NDP Quantity": Quantity_text,
                                    "NDP Total Value": tota_value_ndp,
                                    "NDP Export Value": Export_value_ndp,
                                    "Import GD Machine No": Import_GD_Machine_Number_ndp,
                                    "Export GD Number": Export_GD_Number_ndp,
                                    "Calculated Ratio": ratio_str,
                                    **input_goods_data
                                }
                                
                                non_duty_paid_rows.append(ndp_row_data)
                            except:
                                continue

                        # Build and add rows directly - NO separators
                        rows = build_excel_rows(gd_header, item_details, non_duty_paid_rows)
                        all_rows.extend(rows)

                        driver.close()
                        driver.switch_to.window(sub_window_1)

                    driver.close()
                    driver.switch_to.window(original_window)

                except Exception as e:
                    print(f"❌ Error: {e}")
                    try:
                        if len(driver.window_handles) > 1:
                            driver.close()
                        driver.switch_to.window(original_window)
                    except:
                        pass
                    continue

            if not should_continue:
                break
            
            print(f"\n   🔍 Checking for next page...")
            if has_next_page(hw):
                print(f"   ➡️ Moving to next page...")
                if click_next_page(hw):
                    page_num = get_current_page_number(hw)
                    time.sleep(0.8)
                    continue
                else:
                    print(f"   🛑 Failed to navigate - stopping")
                    break
            else:
                print(f"   ✅ No more pages - stopping")
                break

        print(f"\n{'='*60}")
        print(f"✅ Scraping completed")
        print(f"   Total records scraped: {total_records_scraped}")
        print(f"{'='*60}")

        if all_rows:
            export_to_excel(all_rows)
            print(f"\n✅ FINAL: Exported {len(all_rows)} total rows to Excel")
        else:
            print("\n⚠️ No data to export")

        if progress_callback:
            progress_callback("All scraping completed!")

    except Exception as e:
        print(f"❌ Fatal Error: {e}")
        import traceback
        traceback.print_exc()
        if progress_callback:
            progress_callback(f"❌ Fatal Error: {e}")

    finally:
        driver.quit()