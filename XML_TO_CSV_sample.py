import zipfile
import os
import pandas as pd
import xml.etree.ElementTree as ET
from pathlib import Path
import uuid

zip_file_path="C:/Users/sri.sakthivel/Downloads/f2-diag analyze.zip"
output_dir = "extracted_files"
merged_csv_path = "merged_output.csv"

Path(output_dir).mkdir(parents=True, exist_ok=True)

desired_data = {
    "vehicleInfo": ["longVIN"],
    "testInfo": ["testTime"],
    "result": ["testStepName", "resultID", "param1", "resultName", "resultValueStr", "minValueStr", "maxValueStr"]
}

COLUMN_ORDER = [
    "source_file",
    "longVIN",
    "testTime",
    "testStepName",
    "resultID",
    "param1",
    "resultName",
    "resultValueStr",
    "minValueStr",
    "maxValueStr"
]

COLUMN_MAPPING = {
    "source_file": "source_file",
    "testResult_vehicleInfo_longVIN": "longVIN",
    "testResult_testInfo_testTime": "testTime",
    "testResult_testInfo_result_testStepName": "testStepName",
    "testResult_testInfo_result_resultID": "resultID",
    "testResult_testInfo_result_param1": "param1",
    "testResult_testInfo_result_resultName": "resultName",
    "testResult_testInfo_result_resultValueStr": "resultValueStr",
    "testResult_testInfo_result_minValueStr": "minValueStr",
    "testResult_testInfo_result_maxValueStr": "maxValueStr"
}

DEBUG_MODE = False

def extract_xml_files(zip_path, output_dir):
    xml_files = []
    try:
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            file_list = zip_ref.namelist()
            print(f"Files in zip: {file_list}")
            if not file_list:
                print("Zip file is empty.")
                return xml_files
            zip_ref.extractall(output_dir)
            print(f"Extracted to: {output_dir}")
            for file_name in file_list:
                if file_name.endswith('.xml'):
                    xml_path = os.path.join(output_dir, file_name)
                    if os.path.exists(xml_path):
                        xml_files.append(xml_path)
                    else:
                        print(f"Warning: {xml_path} not found after extraction.")
            print(f"Found XML files: {xml_files}")
    except FileNotFoundError:
        print(f"Zip file not found: {zip_path}")
    except zipfile.BadZipFile:
        print(f"Invalid or corrupt zip file: {zip_path}")
    except Exception as e:
        print(f"Error extracting zip: {e}")
    return xml_files

def scrape_selected_data(xml_file, desired_data):
    
    data = []
    filename = os.path.basename(xml_file)
    try:
        tree = ET.parse(xml_file)
        root = tree.getroot()
        print(f"Processing {xml_file}, root tag: {root.tag}, namespace: {getattr(root, 'tag', 'No namespace')}")
        context_values = {"longVIN": None, "testTime": None}

        def clean_tag(tag):
            return tag.split('}')[-1] if '}' in tag else tag

        def process_element(elem, parent_path=""):
            full_path = f"{parent_path}{clean_tag(elem.tag)}" if parent_path else clean_tag(elem.tag)
            print(f"Processing tag: {full_path}, all attributes: {dict(elem.attrib)}")
            
            if clean_tag(elem.tag) in desired_data:
                tag = clean_tag(elem.tag)
                for attr in desired_data[tag]:
                    value = elem.attrib.get(attr)
                    if value is not None and not value.startswith("#"):
                        column_name = f"{full_path}_{attr}"
                        print(f"Found attribute: {column_name} = {value}")
                        if tag == "vehicleInfo" and attr == "longVIN":
                            context_values["longVIN"] = value
                            print(f"Set context longVIN: {context_values['longVIN']}")
                        elif tag == "testInfo" and attr == "testTime":
                            context_values["testTime"] = value
                            print(f"Set context testTime: {context_values['testTime']}")
                        elif tag == "result":
                            if DEBUG_MODE or elem.attrib.get("resultName") in ["STAT_REAL_SOC_WERT"]:
                                row = {
                                    "source_file": filename,
                                    "testResult_vehicleInfo_longVIN": context_values["longVIN"],
                                    "testResult_testInfo_testTime": context_values["testTime"]
                                }
                                # Capture all desired result attributes
                                for key in desired_data["result"]:
                                    row[f"testResult_testInfo_result_{key}"] = elem.attrib.get(key) or None
                                    print(f"Extracted {key} = {elem.attrib.get(key)}")
                                data.append(row)
                                print(f"Appended row for result: {row}")

            for child in elem:
                process_element(child, f"{full_path}_")

        process_element(root)
        
        print(f"Extracted {len(data)} rows from {xml_file} with context values: {context_values}")
        return data
    except ET.ParseError as e:
        print(f"Malformed XML in {xml_file}: {e}")
        return []
    except Exception as e:
        print(f"Error parsing {xml_file}: {e}")
        return []

def xml_to_csv(xml_file, csv_output, desired_data):

    data = scrape_selected_data(xml_file, desired_data)
    if data:
        mapped_data = []
        for row in data:
            mapped_row = {COLUMN_MAPPING.get(k, k): v for k, v in row.items()}
            mapped_data.append(mapped_row)

        all_columns = COLUMN_ORDER
        for row in mapped_data:
            for col in all_columns:
                if col not in row:
                    row[col] = None

        df = pd.DataFrame(mapped_data, columns=all_columns)
        df = df.drop_duplicates()
        df.to_csv(csv_output, index=False)
        print(f"Converted {xml_file} to {csv_output}")
    else:
        print(f"No data extracted from {xml_file}")

def merge_csv_files(csv_files, output_path):

    if not csv_files:
        print("No CSV files to merge.")
        return
    dfs = []
    for csv_file in csv_files:
        try:
            df = pd.read_csv(csv_file)
            dfs.append(df)
            print(f"Loaded {csv_file}")
        except Exception as e:
            print(f"Error reading {csv_file}: {e}")
    if dfs:
        merged_df = pd.concat(dfs, ignore_index=True)
        merged_df = merged_df.drop_duplicates()
        merged_df = merged_df[COLUMN_ORDER]
        merged_df.to_csv(output_path, index=False)
        print(f"Merged CSV saved to {output_path}")
    else:
        print("No data to merge.")

def main():
    print(f"Checking zip file: {zip_file_path}")
    if not os.path.exists(zip_file_path):
        print("Zip file does not exist. Please check the path.")
        return

    xml_files = extract_xml_files(zip_file_path, output_dir)
    if not xml_files:
        print("No XML files extracted. Check zip contents or extraction errors.")
        print(f"Current contents of {output_dir}: {os.listdir(output_dir)}")
        return

    csv_files = []
    for xml_file in xml_files:
        csv_filename = f"{uuid.uuid4()}.csv"
        csv_path = os.path.join(output_dir, csv_filename)
        xml_to_csv(xml_file, csv_path, desired_data)
        if os.path.exists(csv_path):
            csv_files.append(csv_path)

    merge_csv_files(csv_files, merged_csv_path)

    print("Processing complete. Check extracted_files for intermediate files.")

if __name__ == "__main__":
    main()