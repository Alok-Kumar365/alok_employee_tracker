"""
Export Module - Export cleaned data to Excel for further analysis
Creates salary calculator and bonus structure templates
"""

import mysql.connector
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.chart import BarChart, PieChart, Reference
from openpyxl.formatting.rule import FormulaRule, ColorScaleRule
from openpyxl.utils import get_column_letter
import os
from datetime import datetime
from db_config import DB_CONFIG
from db_utils import ensure_schema

class ExcelExporter:
    """Export employee data to Excel with analysis templates"""
    
    def __init__(self):
        self.connection = None
        self.output_dir = './exports'
        os.makedirs(self.output_dir, exist_ok=True)
        
        # Styles
        self.header_font = Font(bold=True, color='FFFFFF', size=11)
        self.header_fill = PatternFill(start_color='366092', end_color='366092', fill_type='solid')
        self.header_alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        self.thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
    
    def connect_to_database(self):
        """Establish database connection"""
        try:
            self.connection = mysql.connector.connect(**DB_CONFIG)
            print("✓ Connected to database")
            try:
                ensure_schema(self.connection)
            except Exception:
                pass
            return True
        except Exception as e:
            print(f"✗ Database connection failed: {e}")
            return False
    
    def load_data(self):
        """Load all data from database"""
        if not self.connection:
            if not self.connect_to_database():
                return None, None, None
        
        df_demographics = pd.read_sql("SELECT * FROM employee_demographics", self.connection)
        df_salary = pd.read_sql("SELECT * FROM salary_history", self.connection)
        df_performance = pd.read_sql("SELECT * FROM performance_ratings", self.connection)
        
        return df_demographics, df_salary, df_performance
    
    def style_header_row(self, ws, row_num=1, start_col=1, end_col=None):
        """Apply header styling to a row"""
        if end_col is None:
            end_col = ws.max_column
        
        for col in range(start_col, end_col + 1):
            cell = ws.cell(row=row_num, column=col)
            cell.font = self.header_font
            cell.fill = self.header_fill
            cell.alignment = self.header_alignment
            cell.border = self.thin_border
    
    def auto_fit_columns(self, ws):
        """Auto-fit column widths"""
        for column in ws.columns:
            max_length = 0
            column_letter = get_column_letter(column[0].column)
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width
    
    def create_employee_data_sheet(self, wb, df_demographics, df_salary):
        """Create main employee data sheet"""
        ws = wb.create_sheet("Employee Data")
        
        # Merge dataframes
        latest_salary = df_salary.sort_values('effective_date', ascending=False)
        latest_salary = latest_salary.groupby('employee_id').first().reset_index()
        
        merged = df_demographics.merge(
            latest_salary[['employee_id', 'base_salary', 'monthly_income', 'stock_option_level', 'hourly_rate']],
            on='employee_id',
            how='left'
        )
        
        # Select and rename columns
        export_cols = [
            'employee_id', 'first_name', 'last_name', 'department', 'job_role',
            'job_level', 'hire_date', 'years_at_company', 'base_salary', 'monthly_income',
            'hourly_rate', 'distance_from_home', 'over_time', 'job_satisfaction',
            'work_life_balance', 'attrition', 'status'
        ]
        
        available_cols = [col for col in export_cols if col in merged.columns]
        export_df = merged[available_cols].copy()
        
        # Write data
        for r_idx, row in enumerate(dataframe_to_rows(export_df, index=False, header=True), 1):
            for c_idx, value in enumerate(row, 1):
                cell = ws.cell(row=r_idx, column=c_idx, value=value)
                cell.border = self.thin_border
                if r_idx == 1:
                    cell.font = self.header_font
                    cell.fill = self.header_fill
                    cell.alignment = self.header_alignment
        
        # Format salary columns
        salary_cols = ['base_salary', 'monthly_income', 'hourly_rate']
        for col_name in salary_cols:
            if col_name in available_cols:
                col_idx = available_cols.index(col_name) + 1
                for row in range(2, ws.max_row + 1):
                    ws.cell(row=row, column=col_idx).number_format = '$#,##0.00'
        
        self.auto_fit_columns(ws)
        
        # Add conditional formatting for attrition
        attrition_col = available_cols.index('attrition') + 1 if 'attrition' in available_cols else None
        if attrition_col:
            col_letter = get_column_letter(attrition_col)
            red_fill = PatternFill(start_color='FFCCCC', end_color='FFCCCC', fill_type='solid')
            for row in range(2, ws.max_row + 1):
                if ws.cell(row=row, column=attrition_col).value == 'Yes':
                    for col in range(1, ws.max_column + 1):
                        ws.cell(row=row, column=col).fill = red_fill
        
        return export_df
    
    def create_salary_calculator_sheet(self, wb):
        """Create salary calculator template"""
        ws = wb.create_sheet("Salary Calculator")
        
        # Title
        ws.merge_cells('A1:G1')
        ws['A1'] = 'SALARY CALCULATOR TOOL'
        ws['A1'].font = Font(bold=True, size=16, color='366092')
        ws['A1'].alignment = Alignment(horizontal='center')
        
        # Section 1: Salary Lookup
        ws['A3'] = 'SALARY LOOKUP'
        ws['A3'].font = Font(bold=True, size=12)
        
        headers = ['Job Level', 'Min Salary', 'Mid Salary', 'Max Salary', 'Hourly Rate (Min)', 'Hourly Rate (Max)']
        for col, header in enumerate(headers, 1):
            ws.cell(row=4, column=col, value=header)
        self.style_header_row(ws, 4, 1, 6)
        
        # Salary bands
        salary_bands = [
            (1, 35000, 42500, 50000),
            (2, 50000, 60000, 70000),
            (3, 70000, 85000, 100000),
            (4, 100000, 125000, 150000),
            (5, 150000, 200000, 250000)
        ]
        
        for row_idx, (level, min_sal, mid_sal, max_sal) in enumerate(salary_bands, 5):
            ws.cell(row=row_idx, column=1, value=level)
            ws.cell(row=row_idx, column=2, value=min_sal)
            ws.cell(row=row_idx, column=3, value=mid_sal)
            ws.cell(row=row_idx, column=4, value=max_sal)
            ws.cell(row=row_idx, column=5, value=f'=B{row_idx}/2080')  # Annual / 2080 work hours
            ws.cell(row=row_idx, column=6, value=f'=D{row_idx}/2080')
            
            for col in range(2, 7):
                ws.cell(row=row_idx, column=col).number_format = '$#,##0.00'
        
        # Section 2: Individual Salary Calculator
        ws['A12'] = 'INDIVIDUAL SALARY CALCULATOR'
        ws['A12'].font = Font(bold=True, size=12)
        
        input_labels = [
            ('Base Salary:', 'B14', 'C14'),
            ('Raise Percentage:', 'B15', 'C15'),
            ('Bonus Percentage:', 'B16', 'C16'),
            ('Stock Options (Level 0-3):', 'B17', 'C17'),
        ]
        
        ws['A14'] = 'Base Salary:'
        ws['B14'] = 75000
        ws['A15'] = 'Raise Percentage:'
        ws['B15'] = 5
        ws['A16'] = 'Bonus Percentage:'
        ws['B16'] = 10
        ws['A17'] = 'Stock Option Level:'
        ws['B17'] = 1
        ws['A18'] = 'Stock Value per Level:'
        ws['B18'] = 5000
        
        # Calculated fields
        ws['A20'] = 'CALCULATED VALUES'
        ws['A20'].font = Font(bold=True)
        
        ws['A21'] = 'New Salary After Raise:'
        ws['B21'] = '=B14*(1+B15/100)'
        ws['A22'] = 'Bonus Amount:'
        ws['B22'] = '=B21*(B16/100)'
        ws['A23'] = 'Stock Value:'
        ws['B23'] = '=B17*B18'
        ws['A24'] = 'Total Compensation:'
        ws['B24'] = '=B21+B22+B23'
        ws['B24'].font = Font(bold=True, color='006400')
        
        ws['A26'] = 'Monthly Salary:'
        ws['B26'] = '=B21/12'
        ws['A27'] = 'Hourly Rate:'
        ws['B27'] = '=B21/2080'
        ws['A28'] = 'Daily Rate:'
        ws['B28'] = '=B21/260'
        
        # Format currency cells
        for row in [14, 18, 21, 22, 23, 24, 26, 27, 28]:
            ws.cell(row=row, column=2).number_format = '$#,##0.00'
        
        # Format percentage cells
        ws['B15'].number_format = '0.00%'
        ws['B16'].number_format = '0.00%'
        
        self.auto_fit_columns(ws)
        
        # Add instructions
        ws['E12'] = 'INSTRUCTIONS'
        ws['E12'].font = Font(bold=True, size=12)
        ws['E13'] = '1. Enter base salary in B14'
        ws['E14'] = '2. Enter raise percentage in B15'
        ws['E15'] = '3. Enter bonus percentage in B16'
        ws['E16'] = '4. Enter stock option level (0-3) in B17'
        ws['E17'] = '5. View calculated compensation below'
    
    def create_bonus_structure_sheet(self, wb):
        """Create bonus structure template"""
        ws = wb.create_sheet("Bonus Structure")
        
        # Title
        ws.merge_cells('A1:H1')
        ws['A1'] = 'BONUS STRUCTURE CALCULATOR'
        ws['A1'].font = Font(bold=True, size=16, color='366092')
        ws['A1'].alignment = Alignment(horizontal='center')
        
        # Section 1: Performance-Based Bonus Matrix
        ws['A3'] = 'PERFORMANCE-BASED BONUS MATRIX'
        ws['A3'].font = Font(bold=True, size=12)
        
        headers = ['Performance Rating', 'Rating Description', 'Bonus %', 'Min Bonus', 'Max Bonus', 'Typical Payout']
        for col, header in enumerate(headers, 1):
            ws.cell(row=4, column=col, value=header)
        self.style_header_row(ws, 4, 1, 6)
        
        # Bonus matrix data
        bonus_matrix = [
            (1, 'Needs Improvement', 0, 0, 0, 0),
            (2, 'Meets Some Expectations', 2, 1000, 2500, 1500),
            (3, 'Meets Expectations', 5, 2500, 5000, 3500),
            (4, 'Exceeds Expectations', 10, 5000, 10000, 7500),
            (5, 'Outstanding', 15, 10000, 20000, 15000)
        ]
        
        for row_idx, (rating, desc, pct, min_b, max_b, typical) in enumerate(bonus_matrix, 5):
            ws.cell(row=row_idx, column=1, value=rating)
            ws.cell(row=row_idx, column=2, value=desc)
            ws.cell(row=row_idx, column=3, value=pct/100)
            ws.cell(row=row_idx, column=4, value=min_b)
            ws.cell(row=row_idx, column=5, value=max_b)
            ws.cell(row=row_idx, column=6, value=typical)
            
            ws.cell(row=row_idx, column=3).number_format = '0%'
            for col in [4, 5, 6]:
                ws.cell(row=row_idx, column=col).number_format = '$#,##0'
                ws.cell(row=row_idx, column=col).border = self.thin_border
        
        # Section 2: Tenure-Based Bonus Adjustments
        ws['A12'] = 'TENURE-BASED ADJUSTMENTS'
        ws['A12'].font = Font(bold=True, size=12)
        
        headers2 = ['Years of Service', 'Adjustment Factor', 'Description']
        for col, header in enumerate(headers2, 1):
            ws.cell(row=13, column=col, value=header)
        self.style_header_row(ws, 13, 1, 3)
        
        tenure_adjustments = [
            ('0-1 years', 0.75, 'New employee'),
            ('1-3 years', 1.00, 'Standard'),
            ('3-5 years', 1.10, 'Experienced'),
            ('5-10 years', 1.20, 'Senior'),
            ('10+ years', 1.30, 'Long-term')
        ]
        
        for row_idx, (tenure, factor, desc) in enumerate(tenure_adjustments, 14):
            ws.cell(row=row_idx, column=1, value=tenure)
            ws.cell(row=row_idx, column=2, value=factor)
            ws.cell(row=row_idx, column=3, value=desc)
        
        # Section 3: Individual Bonus Calculator
        ws['A21'] = 'INDIVIDUAL BONUS CALCULATOR'
        ws['A21'].font = Font(bold=True, size=12)
        
        ws['A23'] = 'Employee Base Salary:'
        ws['B23'] = 75000
        ws['A24'] = 'Performance Rating (1-5):'
        ws['B24'] = 4
        ws['A25'] = 'Years of Service:'
        ws['B25'] = 3
        ws['A26'] = 'Department Multiplier:'
        ws['B26'] = 1.0
        
        ws['A28'] = 'CALCULATED BONUS'
        ws['A28'].font = Font(bold=True)
        
        # Bonus calculation formulas
        ws['A29'] = 'Base Bonus Rate:'
        ws['B29'] = '=VLOOKUP(B24,A5:C9,3,FALSE)'
        ws['A30'] = 'Tenure Adjustment:'
        ws['B30'] = '=IF(B25<1,0.75,IF(B25<3,1,IF(B25<5,1.1,IF(B25<10,1.2,1.3))))'
        ws['A31'] = 'Calculated Bonus:'
        ws['B31'] = '=B23*B29*B30*B26'
        ws['B31'].font = Font(bold=True, color='006400', size=12)
        
        # Format cells
        ws['B23'].number_format = '$#,##0'
        ws['B29'].number_format = '0%'
        ws['B30'].number_format = '0.00'
        ws['B31'].number_format = '$#,##0.00'
        
        # Section 4: Department Multipliers
        ws['E12'] = 'DEPARTMENT MULTIPLIERS'
        ws['E12'].font = Font(bold=True, size=12)
        
        dept_headers = ['Department', 'Multiplier']
        ws['E13'] = 'Department'
        ws['F13'] = 'Multiplier'
        self.style_header_row(ws, 13, 5, 6)
        
        departments = [
            ('Sales', 1.15),
            ('R&D', 1.10),
            ('IT', 1.05),
            ('Finance', 1.00),
            ('HR', 0.95),
            ('Operations', 1.00),
            ('Marketing', 1.05),
            ('Customer Service', 0.95)
        ]
        
        for row_idx, (dept, mult) in enumerate(departments, 14):
            ws.cell(row=row_idx, column=5, value=dept)
            ws.cell(row=row_idx, column=6, value=mult)
        
        self.auto_fit_columns(ws)
    
    def create_summary_sheet(self, wb, df_demographics, df_salary):
        """Create summary statistics sheet"""
        ws = wb.create_sheet("Summary Statistics")
        
        # Title
        ws.merge_cells('A1:D1')
        ws['A1'] = 'EMPLOYEE DATA SUMMARY'
        ws['A1'].font = Font(bold=True, size=16, color='366092')
        ws['A1'].alignment = Alignment(horizontal='center')
        
        ws['A2'] = f'Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}'
        ws['A2'].font = Font(italic=True, size=10)
        
        # Overall Statistics
        ws['A4'] = 'OVERALL STATISTICS'
        ws['A4'].font = Font(bold=True, size=12)
        
        latest_salary = df_salary.sort_values('effective_date', ascending=False)
        latest_salary = latest_salary.groupby('employee_id').first().reset_index()
        merged = df_demographics.merge(latest_salary[['employee_id', 'base_salary']], on='employee_id', how='left')
        
        stats = [
            ('Total Employees', len(df_demographics)),
            ('Active Employees', len(df_demographics[df_demographics['status'] == 'Active'])),
            ('Attrition Count', len(df_demographics[df_demographics['attrition'] == 'Yes'])),
            ('Attrition Rate', f"{(df_demographics['attrition'] == 'Yes').mean()*100:.1f}%"),
            ('Avg Years at Company', f"{df_demographics['years_at_company'].mean():.1f}"),
            ('Avg Distance from Home', f"{df_demographics['distance_from_home'].mean():.1f}"),
            ('Avg Job Satisfaction', f"{df_demographics['job_satisfaction'].mean():.2f}"),
            ('Avg Salary', f"${merged['base_salary'].mean():,.2f}"),
            ('Min Salary', f"${merged['base_salary'].min():,.2f}"),
            ('Max Salary', f"${merged['base_salary'].max():,.2f}"),
        ]
        
        for row_idx, (metric, value) in enumerate(stats, 5):
            ws.cell(row=row_idx, column=1, value=metric)
            ws.cell(row=row_idx, column=2, value=value)
        
        # Department breakdown
        ws['A17'] = 'DEPARTMENT BREAKDOWN'
        ws['A17'].font = Font(bold=True, size=12)
        
        headers = ['Department', 'Employees', 'Attrition Rate', 'Avg Salary', 'Avg Satisfaction']
        for col, header in enumerate(headers, 1):
            ws.cell(row=18, column=col, value=header)
        self.style_header_row(ws, 18, 1, 5)
        
        dept_stats = merged.groupby('department').agg({
            'employee_id': 'count',
            'attrition': lambda x: f"{(x == 'Yes').mean()*100:.1f}%",
            'base_salary': lambda x: f"${x.mean():,.0f}",
            'job_satisfaction': 'mean'
        }).reset_index()
        
        for row_idx, (_, row) in enumerate(dept_stats.iterrows(), 19):
            ws.cell(row=row_idx, column=1, value=row['department'])
            ws.cell(row=row_idx, column=2, value=row['employee_id'])
            ws.cell(row=row_idx, column=3, value=row['attrition'])
            ws.cell(row=row_idx, column=4, value=row['base_salary'])
            ws.cell(row=row_idx, column=5, value=f"{row['job_satisfaction']:.2f}")
        
        self.auto_fit_columns(ws)
    
    def export_complete_workbook(self):
        """Create and save complete Excel workbook"""
        print("\n" + "="*60)
        print("EXPORTING DATA TO EXCEL")
        print("="*60)
        
        # Load data
        df_demographics, df_salary, df_performance = self.load_data()
        if df_demographics is None:
            return None
        
        # Create workbook
        wb = Workbook()
        
        # Remove default sheet
        default_sheet = wb.active
        wb.remove(default_sheet)
        
        # Create sheets
        print("\nCreating Excel sheets...")
        
        print("  ✓ Creating Employee Data sheet...")
        self.create_employee_data_sheet(wb, df_demographics, df_salary)
        
        print("  ✓ Creating Salary Calculator sheet...")
        self.create_salary_calculator_sheet(wb)
        
        print("  ✓ Creating Bonus Structure sheet...")
        self.create_bonus_structure_sheet(wb)
        
        print("  ✓ Creating Summary Statistics sheet...")
        self.create_summary_sheet(wb, df_demographics, df_salary)
        
        # Save workbook
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f'{self.output_dir}/employee_tracker_{timestamp}.xlsx'
        wb.save(filename)
        
        print(f"\n✓ Excel workbook saved to: {filename}")
        print("="*60)
        
        return filename
    
    def close_connection(self):
        """Close database connection"""
        if self.connection and self.connection.is_connected():
            self.connection.close()


if __name__ == "__main__":
    exporter = ExcelExporter()
    exporter.export_complete_workbook()
    exporter.close_connection()