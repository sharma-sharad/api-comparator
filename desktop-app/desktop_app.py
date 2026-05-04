import customtkinter as ctk
from tkinter import filedialog, messagebox
import threading
import pandas as pd
import json
import time
import os

from api_client import execute_test_case
from comparator import compare_responses, compare_status_codes
from report_generator import process_test_result, generate_summary, generate_csv_report

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class APITesterApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("API Comparison Testing Framework")
        self.geometry("1100x750")

        # --- Sidebar ---
        self.sidebar_frame = ctk.CTkFrame(self, width=200, corner_radius=0)
        self.sidebar_frame.pack(side="left", fill="y")
        
        self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="🔀 API Tester", font=ctk.CTkFont(size=20, weight="bold"))
        self.logo_label.pack(pady=20, padx=20)

        self.timeout_label = ctk.CTkLabel(self.sidebar_frame, text="Timeout (sec):")
        self.timeout_label.pack(pady=(10, 0), padx=20, anchor="w")
        self.timeout_slider = ctk.CTkSlider(self.sidebar_frame, from_=5, to=120, number_of_steps=115)
        self.timeout_slider.set(30)
        self.timeout_slider.pack(pady=10, padx=20)

        self.ignore_label = ctk.CTkLabel(self.sidebar_frame, text="Ignore Paths (one per line):")
        self.ignore_label.pack(pady=(10, 0), padx=20, anchor="w")
        self.ignore_textbox = ctk.CTkTextbox(self.sidebar_frame, height=100)
        self.ignore_textbox.pack(pady=5, padx=20, fill="x")

        # --- Main View ---
        self.main_frame = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.main_frame.pack(side="right", fill="both", expand=True)

        self.tabview = ctk.CTkTabview(self.main_frame)
        self.tabview.pack(fill="both", expand=True, padx=20, pady=20)
        self.tabview.add("Bulk Testing")
        self.tabview.add("Single Test")

        self.setup_bulk_tab()
        self.setup_single_tab()
        
        self.bulk_results = None

    def get_ignore_paths(self):
        paths_str = self.ignore_textbox.get("1.0", "end-1c")
        return [p.strip() for p in paths_str.split("\n") if p.strip()]

    # ================= BULK TAB =================
    def setup_bulk_tab(self):
        tab = self.tabview.tab("Bulk Testing")
        
        self.bulk_top_frame = ctk.CTkFrame(tab, fg_color="transparent")
        self.bulk_top_frame.pack(fill="x", pady=10)
        
        self.upload_btn = ctk.CTkButton(self.bulk_top_frame, text="Upload CSV File", command=self.upload_csv)
        self.upload_btn.pack(side="left", padx=10)
        
        self.file_label = ctk.CTkLabel(self.bulk_top_frame, text="No file selected")
        self.file_label.pack(side="left", padx=10)
        
        self.run_bulk_btn = ctk.CTkButton(tab, text="🚀 Run All Tests", command=self.run_bulk_tests_thread, state="disabled", fg_color="green", hover_color="darkgreen")
        self.run_bulk_btn.pack(fill="x", padx=10, pady=10)
        
        self.progress_bar = ctk.CTkProgressBar(tab)
        self.progress_bar.pack(fill="x", padx=10, pady=5)
        self.progress_bar.set(0)
        self.progress_label = ctk.CTkLabel(tab, text="")
        self.progress_label.pack(pady=5)
        
        self.bulk_summary_textbox = ctk.CTkTextbox(tab, height=200, state="disabled")
        self.bulk_summary_textbox.pack(fill="both", expand=True, padx=10, pady=10)
        
        self.export_btn = ctk.CTkButton(tab, text="📥 Export Full Report (CSV)", command=self.export_report, state="disabled")
        self.export_btn.pack(pady=10)
        
        self.test_cases = []

    def upload_csv(self):
        file_path = filedialog.askopenfilename(filetypes=[("CSV Files", "*.csv")])
        if file_path:
            try:
                df = pd.read_csv(file_path)
                required = {"test_name", "api_type", "method", "legacy_url", "new_url"}
                if not required.issubset(set(df.columns)):
                    messagebox.showerror("Error", f"Missing required columns. Found: {', '.join(df.columns)}")
                    return
                
                self.file_label.configure(text=os.path.basename(file_path))
                self.test_cases = []
                for _, row in df.iterrows():
                    self.test_cases.append({
                        "test_name": str(row.get("test_name", "")),
                        "api_type": str(row.get("api_type", "REST")),
                        "method": str(row.get("method", "GET")),
                        "legacy_url": str(row.get("legacy_url", "")),
                        "new_url": str(row.get("new_url", "")),
                        "legacy_headers": str(row.get("legacy_headers", "")),
                        "new_headers": str(row.get("new_headers", "")),
                        "legacy_body": str(row.get("legacy_body", "")),
                        "new_body": str(row.get("new_body", "")),
                        "response_mapping": str(row.get("response_mapping", "")),
                    })
                self.run_bulk_btn.configure(state="normal")
                messagebox.showinfo("Success", f"Loaded {len(self.test_cases)} test cases.")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load CSV: {str(e)}")

    def run_bulk_tests_thread(self):
        self.run_bulk_btn.configure(state="disabled")
        self.upload_btn.configure(state="disabled")
        self.export_btn.configure(state="disabled")
        threading.Thread(target=self.run_bulk_tests, daemon=True).start()

    def run_bulk_tests(self):
        timeout = int(self.timeout_slider.get())
        ignore_paths = self.get_ignore_paths()
        
        results = []
        total = len(self.test_cases)
        
        for i, tc in enumerate(self.test_cases):
            self.progress_bar.set((i) / total)
            self.progress_label.configure(text=f"Running: {tc.get('test_name', 'Test')} ({i+1}/{total})")
            
            execution = execute_test_case(tc, timeout=timeout)
            legacy_body = execution["legacy_result"].get("body")
            new_body = execution["new_result"].get("body")
            mapping = execution.get("response_mapping", {})
            
            comp = compare_responses(legacy_body, new_body, ignore_paths=ignore_paths, response_mapping=mapping)
            status_comp = compare_status_codes(
                execution["legacy_result"].get("status_code"),
                execution["new_result"].get("status_code")
            )
            processed = process_test_result(execution, comp, status_comp)
            results.append(processed)
        
        self.progress_bar.set(1.0)
        self.progress_label.configure(text="✅ All tests completed!")
        self.bulk_results = results
        
        summary = generate_summary(results)
        summary_text = (
            f"--- RESULTS SUMMARY ---\n"
            f"Total Tests: {summary['total']}\n"
            f"✅ Matched: {summary['matched']}\n"
            f"❌ Mismatched: {summary['mismatched']}\n"
            f"⚠️ Errors: {summary['errors']}\n"
            f"Match Rate: {summary['match_rate']}\n"
        )
        self.bulk_summary_textbox.configure(state="normal")
        self.bulk_summary_textbox.delete("1.0", "end")
        self.bulk_summary_textbox.insert("1.0", summary_text)
        self.bulk_summary_textbox.configure(state="disabled")
        
        self.run_bulk_btn.configure(state="normal")
        self.upload_btn.configure(state="normal")
        self.export_btn.configure(state="normal")

    def export_report(self):
        if not self.bulk_results:
            return
        file_path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV Files", "*.csv")])
        if file_path:
            df = generate_csv_report(self.bulk_results)
            df.to_csv(file_path, index=False)
            messagebox.showinfo("Success", f"Report saved to {file_path}")

    # ================= SINGLE TAB =================
    def setup_single_tab(self):
        tab = self.tabview.tab("Single Test")
        scroll = ctk.CTkScrollableFrame(tab, fg_color="transparent")
        scroll.pack(fill="both", expand=True)

        row1 = ctk.CTkFrame(scroll, fg_color="transparent")
        row1.pack(fill="x", pady=5)
        
        self.api_type_var = ctk.StringVar(value="REST")
        ctk.CTkLabel(row1, text="API Type:").pack(side="left", padx=5)
        ctk.CTkOptionMenu(row1, values=["REST", "SOAP"], variable=self.api_type_var).pack(side="left", padx=5)
        
        self.method_var = ctk.StringVar(value="GET")
        ctk.CTkLabel(row1, text="Method:").pack(side="left", padx=5)
        ctk.CTkOptionMenu(row1, values=["GET", "POST", "PUT", "DELETE", "PATCH"], variable=self.method_var).pack(side="left", padx=5)

        self.leg_url = ctk.CTkEntry(scroll, placeholder_text="Legacy API URL")
        self.leg_url.pack(fill="x", pady=5)
        self.new_url = ctk.CTkEntry(scroll, placeholder_text="New API URL")
        self.new_url.pack(fill="x", pady=5)

        split_frame = ctk.CTkFrame(scroll, fg_color="transparent")
        split_frame.pack(fill="x", pady=10)
        
        left = ctk.CTkFrame(split_frame)
        left.pack(side="left", fill="both", expand=True, padx=5)
        ctk.CTkLabel(left, text="Legacy Request").pack()
        self.leg_headers = ctk.CTkTextbox(left, height=60)
        self.leg_headers.insert("1.0", '{"Authorization": "Bearer ..."}')
        self.leg_headers.pack(fill="x", pady=5, padx=5)
        self.leg_body = ctk.CTkTextbox(left, height=80)
        self.leg_body.insert("1.0", '{"key": "val"}')
        self.leg_body.pack(fill="x", pady=5, padx=5)

        right = ctk.CTkFrame(split_frame)
        right.pack(side="right", fill="both", expand=True, padx=5)
        ctk.CTkLabel(right, text="New Request").pack()
        self.new_headers = ctk.CTkTextbox(right, height=60)
        self.new_headers.insert("1.0", '{"Authorization": "Bearer ..."}')
        self.new_headers.pack(fill="x", pady=5, padx=5)
        self.new_body = ctk.CTkTextbox(right, height=80)
        self.new_body.insert("1.0", '{"new_key": "val"}')
        self.new_body.pack(fill="x", pady=5, padx=5)

        ctk.CTkLabel(scroll, text="Response Field Mapping (JSON):").pack(anchor="w")
        self.mapping_box = ctk.CTkTextbox(scroll, height=60)
        self.mapping_box.insert("1.0", '{"old_field": "new_field"}')
        self.mapping_box.pack(fill="x", pady=5)

        self.run_single_btn = ctk.CTkButton(scroll, text="🚀 Run Single Test", command=self.run_single_thread)
        self.run_single_btn.pack(pady=10)
        
        self.single_out = ctk.CTkTextbox(scroll, height=250, state="disabled")
        self.single_out.pack(fill="both", expand=True, pady=10)

    def run_single_thread(self):
        self.run_single_btn.configure(state="disabled")
        threading.Thread(target=self.run_single_test, daemon=True).start()

    def run_single_test(self):
        tc = {
            "test_name": "Manual Test",
            "api_type": self.api_type_var.get(),
            "method": self.method_var.get(),
            "legacy_url": self.leg_url.get(),
            "new_url": self.new_url.get(),
            "legacy_headers": self.leg_headers.get("1.0", "end-1c"),
            "new_headers": self.new_headers.get("1.0", "end-1c"),
            "legacy_body": self.leg_body.get("1.0", "end-1c"),
            "new_body": self.new_body.get("1.0", "end-1c"),
            "response_mapping": self.mapping_box.get("1.0", "end-1c"),
        }
        
        if not tc["legacy_url"] or not tc["new_url"]:
            self.write_single_out("Error: Both Legacy and New URLs are required.")
            self.run_single_btn.configure(state="normal")
            return
            
        timeout = int(self.timeout_slider.get())
        ignore_paths = self.get_ignore_paths()
        
        self.write_single_out("Executing APIs...")
        
        execution = execute_test_case(tc, timeout=timeout)
        legacy_body = execution["legacy_result"].get("body")
        new_body = execution["new_result"].get("body")
        mapping = execution.get("response_mapping", {})
        
        comp = compare_responses(legacy_body, new_body, ignore_paths=ignore_paths, response_mapping=mapping)
        status_comp = compare_status_codes(
            execution["legacy_result"].get("status_code"),
            execution["new_result"].get("status_code")
        )
        processed = process_test_result(execution, comp, status_comp)
        
        output = (
            f"Status: {processed['status']}\n"
            f"Legacy Status Code: {processed['legacy_status_code']} | New Status Code: {processed['new_status_code']}\n"
            f"Time: {processed['legacy_elapsed_ms']}ms vs {processed['new_elapsed_ms']}ms\n"
            f"Diff Summary: {processed['diff_summary']}\n\n"
            f"Differences:\n{json.dumps(processed['differences'], indent=2)}\n"
        )
        self.write_single_out(output)
        self.run_single_btn.configure(state="normal")

    def write_single_out(self, text):
        self.single_out.configure(state="normal")
        self.single_out.delete("1.0", "end")
        self.single_out.insert("1.0", text)
        self.single_out.configure(state="disabled")

if __name__ == "__main__":
    app = APITesterApp()
    app.mainloop()
