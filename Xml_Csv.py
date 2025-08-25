# -*- coding: utf-8 -*-
"""
Created on Wed Apr 23 08:16:10 2025

@author: Sri.Sakthivel
"""
import zipfile
import os
import pandas as pd
import xml.etree.ElementTree as ET
from pathlib import Path
import uuid

zip_file_path = "D:/PED_PROJECTS/XML_CSV_CONVERSION/f2-diag analyze_Total.zip"
output_dir = "Total_extracted_files"
merged_csv_path = "Final_output_debug_false.csv"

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
            print(f"Total files in zip: {len(file_list)}")
            print(f"Files in zip: {file_list[:10]}... [showing first 10, total {len(file_list)}]")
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
                        print(f"Found XML file: {xml_path}")
                    else:
                        print(f"Warning: {xml_path} not found after extraction.")
            print(f"Total XML files found: {len(xml_files)} out of {len(file_list)} files")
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
            if DEBUG_MODE:
                print(f"Processing tag: {full_path}, all attributes: {dict(elem.attrib)}")
            
            if clean_tag(elem.tag) in desired_data:
                tag = clean_tag(elem.tag)
                for attr in desired_data[tag]:
                    value = elem.attrib.get(attr)
                    if value is not None and not value.startswith("#"):
                        column_name = f"{full_path}_{attr}"
                        if DEBUG_MODE:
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
                                for key in desired_data["result"]:
                                    row[f"testResult_testInfo_result_{key}"] = elem.attrib.get(key) or None
                                    if DEBUG_MODE:
                                        print(f"Extracted {key} = {elem.attrib.get(key)}")
                                data.append(row)
                                if DEBUG_MODE:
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
    if not data:
        print(f"No data extracted from {xml_file}, creating empty CSV.")
        pd.DataFrame(columns=COLUMN_ORDER).to_csv(csv_output, index=False)
    else:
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
        print(f"Converted {xml_file} to {csv_output} with {len(df)} rows")
    return csv_output

def merge_csv_files(csv_files, output_path):
    if not csv_files:
        print("No CSV files to merge.")
        return
    dfs = []
    for csv_file in csv_files:
        try:
            df = pd.read_csv(csv_file)
            dfs.append(df)
            print(f"Loaded {csv_file} with {len(df)} rows")
        except Exception as e:
            print(f"Error reading {csv_file}: {e}")
    if dfs:
        merged_df = pd.concat(dfs, ignore_index=True)
        merged_df = merged_df.drop_duplicates()
        merged_df = merged_df[COLUMN_ORDER]
        merged_df.to_csv(output_path, index=False)
        print(f"Merged CSV saved to {output_path} with {len(merged_df)} rows")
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
    total_xml = len(xml_files)
    print(f"Starting conversion of {total_xml} XML files...")
    for index, xml_file in enumerate(xml_files, 1):
        print(f"Processing XML {index}/{total_xml}: {xml_file}")
        csv_filename = f"{uuid.uuid4()}.csv"
        csv_path = os.path.join(output_dir, csv_filename)
        created_csv = xml_to_csv(xml_file, csv_path, desired_data)
        if os.path.exists(created_csv):
            csv_files.append(created_csv)
            print(f"Added {created_csv} to merge list (Progress: {index}/{total_xml})")
        else:
            print(f"CSV not created for {xml_file} (Progress: {index}/{total_xml})")

    merge_csv_files(csv_files, merged_csv_path)

    print("Processing complete. Check Total_extracted_files for intermediate files and Final_output.csv for the merged result.")
    print(f"Total CSVs created: {len(csv_files)} out of {total_xml} XML files")

if __name__ == "__main__":
    main()