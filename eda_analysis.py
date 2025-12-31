"""
Exploratory Data Analysis (EDA) for Employee Retention & Performance
Comprehensive analysis with visualizations using Seaborn and Matplotlib
"""

import mysql.connector
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
from scipy.stats import chi2_contingency, pointbiserialr
import warnings
import os
from db_config import DB_CONFIG
from db_utils import ensure_schema

warnings.filterwarnings('ignore')

# Set style for all plots
plt.style.use('seaborn-v0_8-whitegrid')
sns.set_palette("husl")

class EmployeeEDA:
    """Class for performing EDA on employee data"""
    
    def __init__(self):
        """Initialize connection and load data"""
        self.connection = None
        self.df_demographics = None
        self.df_salary = None
        self.df_performance = None
        self.df_merged = None
        
        # Create output directory for plots
        self.output_dir = './eda_outputs'
        os.makedirs(self.output_dir, exist_ok=True)
        
    def connect_to_database(self):
        """Establish database connection"""
        try:
            self.connection = mysql.connector.connect(**DB_CONFIG)
            print("✓ Connected to database successfully")
            try:
                ensure_schema(self.connection)
            except Exception:
                # Non-fatal: schema creation is best-effort here
                pass
            return True
        except Exception as e:
            print(f"✗ Database connection failed: {e}")
            return False
    
    def load_data(self):
        """Load all data from database"""
        if not self.connection:
            if not self.connect_to_database():
                return False
        
        print("\nLoading data from database...")
        
        # Load employee demographics
        self.df_demographics = pd.read_sql(
            "SELECT * FROM employee_demographics",
            self.connection
        )
        print(f"  ✓ Loaded {len(self.df_demographics)} employee records")
        
        # Load salary history
        self.df_salary = pd.read_sql(
            "SELECT * FROM salary_history",
            self.connection
        )
        print(f"  ✓ Loaded {len(self.df_salary)} salary records")
        
        # Load performance ratings
        self.df_performance = pd.read_sql(
            "SELECT * FROM performance_ratings",
            self.connection
        )
        print(f"  ✓ Loaded {len(self.df_performance)} performance records")
        
        # Create merged dataset
        self._create_merged_dataset()
        
        return True
    
    def _create_merged_dataset(self):
        """Create a merged dataset for analysis"""
        # Get latest salary for each employee
        latest_salary = self.df_salary.sort_values('effective_date', ascending=False)
        latest_salary = latest_salary.groupby('employee_id').first().reset_index()
        
        # Get latest performance rating for each employee
        if len(self.df_performance) > 0:
            latest_performance = self.df_performance.sort_values('review_date', ascending=False)
            latest_performance = latest_performance.groupby('employee_id').first().reset_index()
        else:
            latest_performance = pd.DataFrame()
        
        # Merge datasets
        self.df_merged = self.df_demographics.merge(
            latest_salary[['employee_id', 'base_salary', 'monthly_income', 'stock_option_level']],
            on='employee_id',
            how='left'
        )
        
        if len(latest_performance) > 0:
            self.df_merged = self.df_merged.merge(
                latest_performance[['employee_id', 'overall_rating', 'training_times_last_year', 
                                   'training_hours', 'goals_achieved']],
                on='employee_id',
                how='left'
            )
        
        # Convert attrition to binary
        self.df_merged['attrition_binary'] = (self.df_merged['attrition'] == 'Yes').astype(int)
        self.df_merged['overtime_binary'] = (self.df_merged['over_time'] == 'Yes').astype(int)
        
        print(f"  ✓ Created merged dataset with {len(self.df_merged)} records")
    
    def basic_statistics(self):
        """Display basic statistics about the dataset"""
        print("\n" + "="*70)
        print("BASIC DATASET STATISTICS")
        print("="*70)
        
        print(f"\nTotal Employees: {len(self.df_merged)}")
        print(f"Active Employees: {len(self.df_merged[self.df_merged['status'] == 'Active'])}")
        print(f"Attrition Count: {self.df_merged['attrition_binary'].sum()}")
        print(f"Attrition Rate: {self.df_merged['attrition_binary'].mean()*100:.2f}%")
        
        print("\n--- Demographics Summary ---")
        print(f"Departments: {self.df_merged['department'].nunique()}")
        print(f"Job Roles: {self.df_merged['job_role'].nunique()}")
        
        print("\n--- Numerical Statistics ---")
        numerical_cols = ['distance_from_home', 'years_at_company', 'base_salary', 
                         'job_satisfaction', 'work_life_balance']
        available_cols = [col for col in numerical_cols if col in self.df_merged.columns]
        print(self.df_merged[available_cols].describe().round(2))
        
        return self.df_merged.describe()
    
    def analyze_attrition_by_distance(self):
        """Analyze correlation between Distance from Home and Attrition"""
        print("\n" + "="*70)
        print("ANALYSIS: DISTANCE FROM HOME vs ATTRITION")
        print("="*70)
        
        fig, axes = plt.subplots(2, 2, figsize=(14, 12))
        
        # 1. Box Plot - Distance by Attrition Status
        ax1 = axes[0, 0]
        sns.boxplot(x='attrition', y='distance_from_home', data=self.df_merged, ax=ax1, palette='Set2')
        ax1.set_title('Distance from Home by Attrition Status', fontsize=12, fontweight='bold')
        ax1.set_xlabel('Attrition')
        ax1.set_ylabel('Distance from Home (miles)')
        
        # 2. Violin Plot
        ax2 = axes[0, 1]
        sns.violinplot(x='attrition', y='distance_from_home', data=self.df_merged, ax=ax2, palette='Set2')
        ax2.set_title('Distribution of Distance by Attrition', fontsize=12, fontweight='bold')
        ax2.set_xlabel('Attrition')
        ax2.set_ylabel('Distance from Home (miles)')
        
        # 3. Attrition Rate by Distance Bins
        ax3 = axes[1, 0]
        self.df_merged['distance_bin'] = pd.cut(
            self.df_merged['distance_from_home'],
            bins=[0, 5, 10, 15, 20, 30, 50],
            labels=['0-5', '6-10', '11-15', '16-20', '21-30', '31-50']
        )
        attrition_by_distance = self.df_merged.groupby('distance_bin')['attrition_binary'].mean() * 100
        attrition_by_distance.plot(kind='bar', ax=ax3, color='coral', edgecolor='black')
        ax3.set_title('Attrition Rate by Distance Range', fontsize=12, fontweight='bold')
        ax3.set_xlabel('Distance from Home (miles)')
        ax3.set_ylabel('Attrition Rate (%)')
        ax3.set_xticklabels(ax3.get_xticklabels(), rotation=45)
        
        # Add value labels
        for i, v in enumerate(attrition_by_distance):
            ax3.text(i, v + 0.5, f'{v:.1f}%', ha='center', fontsize=10)
        
        # 4. KDE Plot
        ax4 = axes[1, 1]
        for attrition_status in ['Yes', 'No']:
            subset = self.df_merged[self.df_merged['attrition'] == attrition_status]
            sns.kdeplot(data=subset['distance_from_home'], ax=ax4, label=f'Attrition: {attrition_status}')
        ax4.set_title('Density Distribution of Distance by Attrition', fontsize=12, fontweight='bold')
        ax4.set_xlabel('Distance from Home (miles)')
        ax4.legend()
        
        plt.tight_layout()
        plt.savefig(f'{self.output_dir}/distance_attrition_analysis.png', dpi=300, bbox_inches='tight')
        plt.show()
        
        # Statistical Tests
        attrited = self.df_merged[self.df_merged['attrition'] == 'Yes']['distance_from_home']
        retained = self.df_merged[self.df_merged['attrition'] == 'No']['distance_from_home']
        
        # T-test
        t_stat, p_value = stats.ttest_ind(attrited, retained)
        
        # Point-biserial correlation
        corr, corr_p = pointbiserialr(
            self.df_merged['attrition_binary'],
            self.df_merged['distance_from_home']
        )
        
        print(f"\n📊 STATISTICAL RESULTS:")
        print(f"   Mean Distance (Attrited): {attrited.mean():.2f} miles")
        print(f"   Mean Distance (Retained): {retained.mean():.2f} miles")
        print(f"   T-statistic: {t_stat:.4f}")
        print(f"   P-value: {p_value:.4f}")
        print(f"   Point-biserial Correlation: {corr:.4f}")
        print(f"   Correlation P-value: {corr_p:.4f}")
        
        if p_value < 0.05:
            print(f"\n   ✓ SIGNIFICANT: Distance from home IS significantly related to attrition")
        else:
            print(f"\n   ✗ NOT SIGNIFICANT: No significant relationship found")
        
        return {'t_statistic': t_stat, 'p_value': p_value, 'correlation': corr}
    
    def analyze_all_correlations(self):
        """Analyze correlations between all factors and attrition"""
        print("\n" + "="*70)
        print("COMPREHENSIVE CORRELATION ANALYSIS")
        print("="*70)
        
        # Select numerical columns for correlation
        numerical_cols = [
            'distance_from_home', 'years_at_company', 'years_in_current_role',
            'years_since_last_promotion', 'job_satisfaction', 'work_life_balance',
            'environment_satisfaction', 'relationship_satisfaction', 'job_level',
            'overtime_binary', 'attrition_binary'
        ]
        
        # Add salary and performance if available
        if 'base_salary' in self.df_merged.columns:
            numerical_cols.insert(-1, 'base_salary')
        if 'overall_rating' in self.df_merged.columns:
            numerical_cols.insert(-1, 'overall_rating')
        
        available_cols = [col for col in numerical_cols if col in self.df_merged.columns]
        
        # Calculate correlation matrix
        corr_matrix = self.df_merged[available_cols].corr()
        
        # Plot correlation heatmap
        fig, ax = plt.subplots(figsize=(14, 12))
        mask = np.triu(np.ones_like(corr_matrix, dtype=bool))
        sns.heatmap(
            corr_matrix, 
            mask=mask,
            annot=True, 
            fmt='.2f', 
            cmap='RdBu_r',
            center=0,
            square=True,
            linewidths=0.5,
            ax=ax,
            annot_kws={'size': 9}
        )
        ax.set_title('Correlation Matrix: Employee Factors', fontsize=14, fontweight='bold')
        plt.tight_layout()
        plt.savefig(f'{self.output_dir}/correlation_matrix.png', dpi=300, bbox_inches='tight')
        plt.show()
        
        # Attrition correlations
        attrition_corr = corr_matrix['attrition_binary'].drop('attrition_binary').sort_values()
        
        print("\n📊 CORRELATIONS WITH ATTRITION (sorted):")
        print("-" * 50)
        for factor, corr in attrition_corr.items():
            direction = "↑" if corr > 0 else "↓"
            strength = "Strong" if abs(corr) > 0.3 else "Moderate" if abs(corr) > 0.1 else "Weak"
            print(f"   {factor:35} {direction} {corr:+.4f} ({strength})")
        
        # Plot attrition correlations bar chart
        fig, ax = plt.subplots(figsize=(12, 8))
        colors = ['red' if x > 0 else 'green' for x in attrition_corr.values]
        attrition_corr.plot(kind='barh', ax=ax, color=colors, edgecolor='black')
        ax.set_title('Factors Correlated with Employee Attrition', fontsize=14, fontweight='bold')
        ax.set_xlabel('Correlation Coefficient')
        ax.axvline(x=0, color='black', linestyle='-', linewidth=0.5)
        ax.axvline(x=0.1, color='gray', linestyle='--', linewidth=0.5, alpha=0.5)
        ax.axvline(x=-0.1, color='gray', linestyle='--', linewidth=0.5, alpha=0.5)
        
        plt.tight_layout()
        plt.savefig(f'{self.output_dir}/attrition_correlations.png', dpi=300, bbox_inches='tight')
        plt.show()
        
        return corr_matrix
    
    def analyze_department_metrics(self):
        """Analyze metrics by department"""
        print("\n" + "="*70)
        print("DEPARTMENT-WISE ANALYSIS")
        print("="*70)
        
        fig, axes = plt.subplots(2, 2, figsize=(16, 14))
        
        # 1. Attrition Rate by Department
        ax1 = axes[0, 0]
        dept_attrition = self.df_merged.groupby('department')['attrition_binary'].mean() * 100
        dept_attrition = dept_attrition.sort_values(ascending=True)
        colors = plt.cm.RdYlGn_r(np.linspace(0.2, 0.8, len(dept_attrition)))
        dept_attrition.plot(kind='barh', ax=ax1, color=colors, edgecolor='black')
        ax1.set_title('Attrition Rate by Department', fontsize=12, fontweight='bold')
        ax1.set_xlabel('Attrition Rate (%)')
        for i, v in enumerate(dept_attrition):
            ax1.text(v + 0.3, i, f'{v:.1f}%', va='center', fontsize=10)
        
        # 2. Average Salary by Department
        ax2 = axes[0, 1]
        if 'base_salary' in self.df_merged.columns:
            dept_salary = self.df_merged.groupby('department')['base_salary'].mean().sort_values()
            dept_salary.plot(kind='barh', ax=ax2, color='steelblue', edgecolor='black')
            ax2.set_title('Average Salary by Department', fontsize=12, fontweight='bold')
            ax2.set_xlabel('Average Base Salary ($)')
            for i, v in enumerate(dept_salary):
                ax2.text(v + 500, i, f'${v:,.0f}', va='center', fontsize=9)
        
        # 3. Employee Count by Department
        ax3 = axes[1, 0]
        dept_count = self.df_merged['department'].value_counts()
        dept_count.plot(kind='pie', ax=ax3, autopct='%1.1f%%', startangle=90, colors=plt.cm.Set3.colors)
        ax3.set_title('Employee Distribution by Department', fontsize=12, fontweight='bold')
        ax3.set_ylabel('')
        
        # 4. Job Satisfaction by Department
        ax4 = axes[1, 1]
        dept_satisfaction = self.df_merged.groupby('department')['job_satisfaction'].mean().sort_values()
        colors = plt.cm.RdYlGn(np.linspace(0.2, 0.8, len(dept_satisfaction)))
        dept_satisfaction.plot(kind='barh', ax=ax4, color=colors, edgecolor='black')
        ax4.set_title('Average Job Satisfaction by Department', fontsize=12, fontweight='bold')
        ax4.set_xlabel('Job Satisfaction (1-4)')
        ax4.set_xlim(1, 4)
        
        plt.tight_layout()
        plt.savefig(f'{self.output_dir}/department_analysis.png', dpi=300, bbox_inches='tight')
        plt.show()
        
        # Print summary table
        dept_summary = self.df_merged.groupby('department').agg({
            'employee_id': 'count',
            'attrition_binary': lambda x: f"{x.mean()*100:.1f}%",
            'base_salary': 'mean' if 'base_salary' in self.df_merged.columns else lambda x: 'N/A',
            'job_satisfaction': 'mean',
            'distance_from_home': 'mean'
        }).round(2)
        dept_summary.columns = ['Employees', 'Attrition Rate', 'Avg Salary', 'Avg Satisfaction', 'Avg Distance']
        
        print("\n📊 DEPARTMENT SUMMARY:")
        print(dept_summary.to_string())
        
        return dept_summary
    
    def analyze_overtime_impact(self):
        """Analyze the impact of overtime on attrition"""
        print("\n" + "="*70)
        print("OVERTIME IMPACT ANALYSIS")
        print("="*70)
        
        fig, axes = plt.subplots(1, 3, figsize=(16, 5))
        
        # 1. Attrition by Overtime Status
        ax1 = axes[0]
        overtime_attrition = self.df_merged.groupby('over_time')['attrition_binary'].mean() * 100
        overtime_attrition.plot(kind='bar', ax=ax1, color=['green', 'red'], edgecolor='black')
        ax1.set_title('Attrition Rate by Overtime Status', fontsize=12, fontweight='bold')
        ax1.set_xlabel('Works Overtime')
        ax1.set_ylabel('Attrition Rate (%)')
        ax1.set_xticklabels(ax1.get_xticklabels(), rotation=0)
        for i, v in enumerate(overtime_attrition):
            ax1.text(i, v + 0.5, f'{v:.1f}%', ha='center', fontsize=12, fontweight='bold')
        
        # 2. Overtime distribution by department
        ax2 = axes[1]
        overtime_by_dept = pd.crosstab(
            self.df_merged['department'], 
            self.df_merged['over_time'], 
            normalize='index'
        ) * 100
        overtime_by_dept.plot(kind='bar', ax=ax2, stacked=True, color=['lightgreen', 'coral'])
        ax2.set_title('Overtime Distribution by Department', fontsize=12, fontweight='bold')
        ax2.set_xlabel('Department')
        ax2.set_ylabel('Percentage')
        ax2.legend(title='Overtime', loc='upper right')
        ax2.set_xticklabels(ax2.get_xticklabels(), rotation=45, ha='right')
        
        # 3. Work-Life Balance by Overtime
        ax3 = axes[2]
        sns.boxplot(x='over_time', y='work_life_balance', data=self.df_merged, ax=ax3, palette='Set2')
        ax3.set_title('Work-Life Balance by Overtime Status', fontsize=12, fontweight='bold')
        ax3.set_xlabel('Works Overtime')
        ax3.set_ylabel('Work-Life Balance Score')
        
        plt.tight_layout()
        plt.savefig(f'{self.output_dir}/overtime_analysis.png', dpi=300, bbox_inches='tight')
        plt.show()
        
        # Chi-square test
        contingency_table = pd.crosstab(self.df_merged['over_time'], self.df_merged['attrition'])
        chi2, p_value, dof, expected = chi2_contingency(contingency_table)
        
        print(f"\n📊 OVERTIME vs ATTRITION:")
        print(f"   Attrition Rate (With OT): {overtime_attrition.get('Yes', 0):.1f}%")
        print(f"   Attrition Rate (No OT): {overtime_attrition.get('No', 0):.1f}%")
        print(f"\n   Chi-square Statistic: {chi2:.4f}")
        print(f"   P-value: {p_value:.4f}")
        print(f"   Degrees of Freedom: {dof}")
        
        if p_value < 0.05:
            print(f"\n   ✓ SIGNIFICANT: Overtime IS significantly related to attrition")
        else:
            print(f"\n   ✗ NOT SIGNIFICANT: No significant relationship found")
    
    def analyze_salary_performance(self):
        """Analyze salary and performance relationships"""
        print("\n" + "="*70)
        print("SALARY & PERFORMANCE ANALYSIS")
        print("="*70)
        
        if 'base_salary' not in self.df_merged.columns:
            print("Salary data not available")
            return
        
        fig, axes = plt.subplots(2, 2, figsize=(14, 12))
        
        # 1. Salary Distribution by Attrition
        ax1 = axes[0, 0]
        sns.boxplot(x='attrition', y='base_salary', data=self.df_merged, ax=ax1, palette='Set2')
        ax1.set_title('Salary Distribution by Attrition Status', fontsize=12, fontweight='bold')
        ax1.set_xlabel('Attrition')
        ax1.set_ylabel('Base Salary ($)')
        ax1.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'${x:,.0f}'))
        
        # 2. Salary vs Job Level
        ax2 = axes[0, 1]
        sns.boxplot(x='job_level', y='base_salary', data=self.df_merged, ax=ax2, palette='viridis')
        ax2.set_title('Salary Distribution by Job Level', fontsize=12, fontweight='bold')
        ax2.set_xlabel('Job Level')
        ax2.set_ylabel('Base Salary ($)')
        ax2.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'${x:,.0f}'))
        
        # 3. Performance Rating Distribution
        ax3 = axes[1, 0]
        if 'overall_rating' in self.df_merged.columns:
            rating_dist = self.df_merged['overall_rating'].value_counts().sort_index()
            rating_dist.plot(kind='bar', ax=ax3, color='steelblue', edgecolor='black')
            ax3.set_title('Performance Rating Distribution', fontsize=12, fontweight='bold')
            ax3.set_xlabel('Overall Rating')
            ax3.set_ylabel('Number of Employees')
            ax3.set_xticklabels(ax3.get_xticklabels(), rotation=0)
        
        # 4. Salary vs Performance
        ax4 = axes[1, 1]
        if 'overall_rating' in self.df_merged.columns:
            sns.boxplot(x='overall_rating', y='base_salary', data=self.df_merged, ax=ax4, palette='coolwarm')
            ax4.set_title('Salary by Performance Rating', fontsize=12, fontweight='bold')
            ax4.set_xlabel('Overall Performance Rating')
            ax4.set_ylabel('Base Salary ($)')
            ax4.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'${x:,.0f}'))
        
        plt.tight_layout()
        plt.savefig(f'{self.output_dir}/salary_performance_analysis.png', dpi=300, bbox_inches='tight')
        plt.show()
        
        # Statistical summary
        print("\n📊 SALARY STATISTICS:")
        print(f"   Overall Mean Salary: ${self.df_merged['base_salary'].mean():,.2f}")
        print(f"   Salary Std Dev: ${self.df_merged['base_salary'].std():,.2f}")
        print(f"   Min Salary: ${self.df_merged['base_salary'].min():,.2f}")
        print(f"   Max Salary: ${self.df_merged['base_salary'].max():,.2f}")
        
        attrited_salary = self.df_merged[self.df_merged['attrition'] == 'Yes']['base_salary'].mean()
        retained_salary = self.df_merged[self.df_merged['attrition'] == 'No']['base_salary'].mean()
        
        print(f"\n   Mean Salary (Attrited): ${attrited_salary:,.2f}")
        print(f"   Mean Salary (Retained): ${retained_salary:,.2f}")
        print(f"   Difference: ${retained_salary - attrited_salary:,.2f}")
    
    def analyze_tenure_attrition(self):
        """Analyze tenure and attrition patterns"""
        print("\n" + "="*70)
        print("TENURE & ATTRITION ANALYSIS")
        print("="*70)
        
        fig, axes = plt.subplots(2, 2, figsize=(14, 12))
        
        # 1. Years at Company Distribution by Attrition
        ax1 = axes[0, 0]
        sns.histplot(data=self.df_merged, x='years_at_company', hue='attrition', 
                    multiple='stack', ax=ax1, palette='Set2', bins=20)
        ax1.set_title('Years at Company Distribution by Attrition', fontsize=12, fontweight='bold')
        ax1.set_xlabel('Years at Company')
        ax1.set_ylabel('Count')
        
        # 2. Attrition Rate by Tenure Bands
        ax2 = axes[0, 1]
        self.df_merged['tenure_band'] = pd.cut(
            self.df_merged['years_at_company'],
            bins=[-1, 1, 3, 5, 10, 20, 50],
            labels=['0-1', '2-3', '4-5', '6-10', '11-20', '20+']
        )
        tenure_attrition = self.df_merged.groupby('tenure_band')['attrition_binary'].mean() * 100
        tenure_attrition.plot(kind='bar', ax=ax2, color='coral', edgecolor='black')
        ax2.set_title('Attrition Rate by Tenure', fontsize=12, fontweight='bold')
        ax2.set_xlabel('Years at Company')
        ax2.set_ylabel('Attrition Rate (%)')
        ax2.set_xticklabels(ax2.get_xticklabels(), rotation=45)
        for i, v in enumerate(tenure_attrition):
            ax2.text(i, v + 0.5, f'{v:.1f}%', ha='center', fontsize=10)
        
        # 3. Years Since Promotion vs Attrition
        ax3 = axes[1, 0]
        sns.boxplot(x='attrition', y='years_since_last_promotion', data=self.df_merged, 
                   ax=ax3, palette='Set2')
        ax3.set_title('Years Since Last Promotion by Attrition', fontsize=12, fontweight='bold')
        ax3.set_xlabel('Attrition')
        ax3.set_ylabel('Years Since Last Promotion')
        
        # 4. Survival-like curve
        ax4 = axes[1, 1]
        for attrition_status in ['Yes', 'No']:
            subset = self.df_merged[self.df_merged['attrition'] == attrition_status]
            sns.kdeplot(data=subset['years_at_company'], ax=ax4, 
                       label=f'Attrition: {attrition_status}', fill=True, alpha=0.3)
        ax4.set_title('Tenure Density by Attrition Status', fontsize=12, fontweight='bold')
        ax4.set_xlabel('Years at Company')
        ax4.legend()
        
        plt.tight_layout()
        plt.savefig(f'{self.output_dir}/tenure_attrition_analysis.png', dpi=300, bbox_inches='tight')
        plt.show()
        
        print("\n📊 TENURE STATISTICS:")
        print(f"   Average Tenure (All): {self.df_merged['years_at_company'].mean():.2f} years")
        attrited_tenure = self.df_merged[self.df_merged['attrition'] == 'Yes']['years_at_company'].mean()
        retained_tenure = self.df_merged[self.df_merged['attrition'] == 'No']['years_at_company'].mean()
        print(f"   Average Tenure (Attrited): {attrited_tenure:.2f} years")
        print(f"   Average Tenure (Retained): {retained_tenure:.2f} years")
    
    def generate_summary_dashboard(self):
        """Generate a comprehensive summary dashboard"""
        print("\n" + "="*70)
        print("GENERATING SUMMARY DASHBOARD")
        print("="*70)
        
        fig = plt.figure(figsize=(20, 16))
        
        # Create grid
        gs = fig.add_gridspec(3, 4, hspace=0.3, wspace=0.3)
        
        # 1. Overall Attrition Rate (KPI)
        ax1 = fig.add_subplot(gs[0, 0])
        attrition_rate = self.df_merged['attrition_binary'].mean() * 100
        ax1.pie([attrition_rate, 100-attrition_rate], 
               labels=['Attrition', 'Retained'],
               colors=['#ff6b6b', '#51cf66'],
               autopct='%1.1f%%',
               startangle=90,
               explode=(0.1, 0))
        ax1.set_title(f'Overall Attrition\n{attrition_rate:.1f}%', fontsize=14, fontweight='bold')
        
        # 2. Employee Count by Department
        ax2 = fig.add_subplot(gs[0, 1:3])
        dept_counts = self.df_merged['department'].value_counts()
        dept_counts.plot(kind='bar', ax=ax2, color='steelblue', edgecolor='black')
        ax2.set_title('Employee Distribution', fontsize=12, fontweight='bold')
        ax2.set_xticklabels(ax2.get_xticklabels(), rotation=45, ha='right')
        
        # 3. Attrition by Department
        ax3 = fig.add_subplot(gs[0, 3])
        dept_attrition = self.df_merged.groupby('department')['attrition_binary'].mean() * 100
        dept_attrition.sort_values().plot(kind='barh', ax=ax3, color='coral', edgecolor='black')
        ax3.set_title('Attrition Rate by Dept', fontsize=12, fontweight='bold')
        ax3.set_xlabel('%')
        
        # 4. Distance vs Attrition
        ax4 = fig.add_subplot(gs[1, 0:2])
        sns.boxplot(x='attrition', y='distance_from_home', data=self.df_merged, ax=ax4, palette='Set2')
        ax4.set_title('Distance from Home vs Attrition', fontsize=12, fontweight='bold')
        
        # 5. Salary Distribution
        ax5 = fig.add_subplot(gs[1, 2:4])
        if 'base_salary' in self.df_merged.columns:
            sns.histplot(data=self.df_merged, x='base_salary', hue='attrition', 
                        multiple='stack', ax=ax5, palette='Set2', bins=30)
            ax5.set_title('Salary Distribution by Attrition', fontsize=12, fontweight='bold')
            ax5.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'${x/1000:.0f}K'))
        
        # 6. Job Satisfaction Heatmap
        ax6 = fig.add_subplot(gs[2, 0:2])
        satisfaction_attrition = pd.crosstab(
            self.df_merged['job_satisfaction'], 
            self.df_merged['attrition']
        )
        sns.heatmap(satisfaction_attrition, annot=True, fmt='d', cmap='RdYlGn_r', ax=ax6)
        ax6.set_title('Job Satisfaction vs Attrition Count', fontsize=12, fontweight='bold')
        
        # 7. Overtime Impact
        ax7 = fig.add_subplot(gs[2, 2])
        overtime_attr = self.df_merged.groupby('over_time')['attrition_binary'].mean() * 100
        overtime_attr.plot(kind='bar', ax=ax7, color=['green', 'red'], edgecolor='black')
        ax7.set_title('Overtime vs Attrition', fontsize=12, fontweight='bold')
        ax7.set_xticklabels(ax7.get_xticklabels(), rotation=0)
        ax7.set_ylabel('Attrition Rate (%)')
        
        # 8. Key Metrics Summary
        ax8 = fig.add_subplot(gs[2, 3])
        ax8.axis('off')
        metrics_text = f"""
        KEY METRICS
        ─────────────────
        Total Employees: {len(self.df_merged):,}
        Attrition Rate: {attrition_rate:.1f}%
        Avg Tenure: {self.df_merged['years_at_company'].mean():.1f} yrs
        Avg Distance: {self.df_merged['distance_from_home'].mean():.1f} mi
        Avg Satisfaction: {self.df_merged['job_satisfaction'].mean():.2f}
        Overtime Rate: {(self.df_merged['over_time']=='Yes').mean()*100:.1f}%
        """
        if 'base_salary' in self.df_merged.columns:
            metrics_text += f"\nAvg Salary: ${self.df_merged['base_salary'].mean():,.0f}"
        
        ax8.text(0.1, 0.5, metrics_text, fontsize=11, family='monospace',
                verticalalignment='center', bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
        
        plt.suptitle('EMPLOYEE RETENTION DASHBOARD', fontsize=18, fontweight='bold', y=1.02)
        plt.tight_layout()
        plt.savefig(f'{self.output_dir}/summary_dashboard.png', dpi=300, bbox_inches='tight')
        plt.show()
        
        print(f"\n✓ Dashboard saved to {self.output_dir}/summary_dashboard.png")
    
    def run_full_analysis(self):
        """Run complete EDA analysis"""
        print("\n" + "="*70)
        print("  EMPLOYEE RETENTION & PERFORMANCE - EXPLORATORY DATA ANALYSIS")
        print("="*70)
        
        if not self.load_data():
            return
        
        # Run all analyses
        self.basic_statistics()
        self.analyze_attrition_by_distance()
        self.analyze_all_correlations()
        self.analyze_department_metrics()
        self.analyze_overtime_impact()
        self.analyze_salary_performance()
        self.analyze_tenure_attrition()
        self.generate_summary_dashboard()
        
        print("\n" + "="*70)
        print("  ANALYSIS COMPLETE!")
        print(f"  All visualizations saved to: {self.output_dir}/")
        print("="*70)
    
    def close_connection(self):
        """Close database connection"""
        if self.connection and self.connection.is_connected():
            self.connection.close()
            print("Database connection closed")


if __name__ == "__main__":
    eda = EmployeeEDA()
    eda.run_full_analysis()
    eda.close_connection()