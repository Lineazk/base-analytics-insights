#!/usr/bin/env python3
"""
Base Analytics Trend Analysis

Statistical analysis and trend identification for Base L2 ecosystem metrics.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
from scipy.stats import pearsonr, spearmanr
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler
import sqlite3
import json
from datetime import datetime, timedelta
import logging
import os
from typing import Dict, List, Any, Tuple
import warnings

warnings.filterwarnings('ignore')

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('trend_analysis.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

class BaseTrendAnalyzer:
    """Analyzes trends and patterns in Base L2 ecosystem metrics"""
    
    def __init__(self, db_path: str = "data/metrics.db"):
        self.db_path = db_path
        self.output_dir = "analysis"
        os.makedirs(self.output_dir, exist_ok=True)
        
        # Set style for plots
        plt.style.use('seaborn-v0_8')
        sns.set_palette("husl")
    
    def load_data(self) -> pd.DataFrame:
        """Load metrics from database"""
        try:
            conn = sqlite3.connect(self.db_path)
            query = "SELECT * FROM daily_metrics ORDER BY date"
            df = pd.read_sql_query(query, conn)
            conn.close()
            
            if df.empty:
                logger.warning("No data found in database")
                return pd.DataFrame()
            
            # Convert date column
            df['date'] = pd.to_datetime(df['date'])
            
            logger.info(f"Loaded {len(df)} records from {df['date'].min()} to {df['date'].max()}")
            return df
            
        except Exception as e:
            logger.error(f"Error loading data: {e}")
            return pd.DataFrame()
    
    def calculate_growth_rates(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate growth rates for key metrics"""
        if df.empty:
            return pd.DataFrame()
        
        df_growth = df.copy()
        
        # Calculate daily growth rates
        numeric_cols = ['active_addresses', 'transactions', 'tvl_usd']
        
        for col in numeric_cols:
            if col in df_growth.columns:
                df_growth[f'{col}_growth_rate'] = df_growth[col].pct_change() * 100
        
        # Calculate moving averages
        for col in numeric_cols:
            if col in df_growth.columns:
                df_growth[f'{col}_ma_7'] = df_growth[col].rolling(window=7).mean()
                df_growth[f'{col}_ma_30'] = df_growth[col].rolling(window=30).mean()
        
        # Calculate cumulative growth
        for col in numeric_cols:
            if col in df_growth.columns and df_growth[col].iloc[0] > 0:
                initial_value = df_growth[col].iloc[0]
                df_growth[f'{col}_cumulative_growth'] = ((df_growth[col] - initial_value) / initial_value) * 100
        
        return df_growth
    
    def detect_anomalies(self, df: pd.DataFrame, threshold: float = 2.0) -> pd.DataFrame:
        """Detect anomalies in metrics using Z-score"""
        if df.empty:
            return pd.DataFrame()
        
        df_anomaly = df.copy()
        numeric_cols = ['active_addresses', 'transactions', 'tvl_usd']
        
        for col in numeric_cols:
            if col in df_anomaly.columns:
                # Calculate Z-scores
                mean_val = df_anomaly[col].mean()
                std_val = df_anomaly[col].std()
                
                if std_val > 0:
                    df_anomaly[f'{col}_zscore'] = (df_anomaly[col] - mean_val) / std_val
                    
                    # Flag anomalies
                    df_anomaly[f'{col}_is_anomaly'] = abs(df_anomaly[f'{col}_zscore']) > threshold
        
        return df_anomaly
    
    def correlation_analysis(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Perform correlation analysis between metrics"""
        if df.empty:
            return {}
        
        numeric_cols = ['active_addresses', 'transactions', 'tvl_usd', 'avg_gas_price_gwei']
        available_cols = [col for col in numeric_cols if col in df.columns]
        
        if len(available_cols) < 2:
            logger.warning("Not enough numeric columns for correlation analysis")
            return {}
        
        correlation_matrix = df[available_cols].corr()
        
        # Calculate p-values for correlations
        p_values = pd.DataFrame(index=correlation_matrix.index, columns=correlation_matrix.columns)
        
        for i, col1 in enumerate(available_cols):
            for j, col2 in enumerate(available_cols):
                if i != j:
                    _, p_val = pearsonr(df[col1].dropna(), df[col2].dropna())
                    p_values.loc[col1, col2] = p_val
                else:
                    p_values.loc[col1, col2] = 1.0
        
        return {
            'correlation_matrix': correlation_matrix.to_dict(),
            'p_values': p_values.to_dict(),
            'significant_correlations': self._get_significant_correlations(correlation_matrix, p_values)
        }
    
    def _get_significant_correlations(self, corr_matrix: pd.DataFrame, p_values: pd.DataFrame, 
                                   threshold: float = 0.05) -> List[Dict[str, Any]]:
        """Get statistically significant correlations"""
        significant = []
        
        for i, col1 in enumerate(corr_matrix.columns):
            for j, col2 in enumerate(corr_matrix.columns):
                if i < j:  # Avoid duplicates
                    corr_val = corr_matrix.loc[col1, col2]
                    p_val = p_values.loc[col1, col2]
                    
                    if abs(corr_val) > 0.3 and p_val < threshold:
                        significant.append({
                            'variable1': col1,
                            'variable2': col2,
                            'correlation': corr_val,
                            'p_value': p_val,
                            'strength': self._interpret_correlation(abs(corr_val))
                        })
        
        return significant
    
    def _interpret_correlation(self, corr_val: float) -> str:
        """Interpret correlation strength"""
        if corr_val >= 0.8:
            return "Very Strong"
        elif corr_val >= 0.6:
            return "Strong"
        elif corr_val >= 0.4:
            return "Moderate"
        elif corr_val >= 0.2:
            return "Weak"
        else:
            return "Very Weak"
    
    def trend_analysis(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Perform linear trend analysis"""
        if df.empty:
            return {}
        
        trends = {}
        numeric_cols = ['active_addresses', 'transactions', 'tvl_usd']
        
        for col in numeric_cols:
            if col in df.columns:
                # Remove NaN values
                clean_data = df[[col, 'date']].dropna()
                if len(clean_data) > 1:
                    X = np.arange(len(clean_data)).reshape(-1, 1)
                    y = clean_data[col].values.reshape(-1, 1)
                    
                    # Fit linear regression
                    model = LinearRegression()
                    model.fit(X, y)
                    
                    # Calculate R-squared
                    r_squared = model.score(X, y)
                    
                    # Get slope (trend)
                    slope = model.coef_[0][0]
                    
                    # Calculate trend direction
                    if slope > 0:
                        direction = "Increasing"
                    elif slope < 0:
                        direction = "Decreasing"
                    else:
                        direction = "Stable"
                    
                    trends[col] = {
                        'slope': slope,
                        'r_squared': r_squared,
                        'direction': direction,
                        'significance': 'High' if r_squared > 0.5 else 'Medium' if r_squared > 0.2 else 'Low'
                    }
        
        return trends
    
    def generate_visualizations(self, df: pd.DataFrame):
        """Generate visualization charts"""
        if df.empty:
            logger.warning("No data for visualization")
            return
        
        # Create output directory for plots
        plot_dir = os.path.join(self.output_dir, "plots")
        os.makedirs(plot_dir, exist_ok=True)
        
        # 1. Time series plot
        self._plot_time_series(df, plot_dir)
        
        # 2. Growth rate plot
        df_growth = self.calculate_growth_rates(df)
        if not df_growth.empty:
            self._plot_growth_rates(df_growth, plot_dir)
        
        # 3. Correlation heatmap
        corr_data = self.correlation_analysis(df)
        if corr_data:
            self._plot_correlation_heatmap(corr_data['correlation_matrix'], plot_dir)
        
        # 4. Anomaly detection plot
        df_anomaly = self.detect_anomalies(df)
        if not df_anomaly.empty:
            self._plot_anomalies(df_anomaly, plot_dir)
        
        logger.info(f"Generated visualizations in {plot_dir}")
    
    def _plot_time_series(self, df: pd.DataFrame, output_dir: str):
        """Plot time series of key metrics"""
        fig, axes = plt.subplots(2, 2, figsize=(15, 10))
        fig.suptitle('Base L2 Ecosystem Metrics - Time Series', fontsize=16, fontweight='bold')
        
        # Active addresses
        if 'active_addresses' in df.columns:
            axes[0, 0].plot(df['date'], df['active_addresses'], linewidth=2, color='blue')
            axes[0, 0].set_title('Daily Active Addresses')
            axes[0, 0].set_xlabel('Date')
            axes[0, 0].set_ylabel('Count')
            axes[0, 0].grid(True, alpha=0.3)
        
        # Transactions
        if 'transactions' in df.columns:
            axes[0, 1].plot(df['date'], df['transactions'], linewidth=2, color='green')
            axes[0, 1].set_title('Daily Transactions')
            axes[0, 1].set_xlabel('Date')
            axes[0, 1].set_ylabel('Count')
            axes[0, 1].grid(True, alpha=0.3)
        
        # TVL
        if 'tvl_usd' in df.columns:
            axes[1, 0].plot(df['date'], df['tvl_usd'], linewidth=2, color='red')
            axes[1, 0].set_title('Total Value Locked (USD)')
            axes[1, 0].set_xlabel('Date')
            axes[1, 0].set_ylabel('USD')
            axes[1, 0].grid(True, alpha=0.3)
        
        # Gas prices
        if 'avg_gas_price_gwei' in df.columns:
            axes[1, 1].plot(df['date'], df['avg_gas_price_gwei'], linewidth=2, color='orange')
            axes[1, 1].set_title('Average Gas Price (Gwei)')
            axes[1, 1].set_xlabel('Date')
            axes[1, 1].set_ylabel('Gwei')
            axes[1, 1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(os.path.join(output_dir, 'time_series.png'), dpi=300, bbox_inches='tight')
        plt.close()
    
    def _plot_growth_rates(self, df: pd.DataFrame, output_dir: str):
        """Plot growth rates"""
        fig, axes = plt.subplots(2, 2, figsize=(15, 10))
        fig.suptitle('Base L2 Growth Rates', fontsize=16, fontweight='bold')
        
        # Active addresses growth rate
        if 'active_addresses_growth_rate' in df.columns:
            axes[0, 0].plot(df['date'], df['active_addresses_growth_rate'], linewidth=2, color='blue')
            axes[0, 0].axhline(y=0, color='black', linestyle='--', alpha=0.5)
            axes[0, 0].set_title('Active Addresses Daily Growth Rate (%)')
            axes[0, 0].set_xlabel('Date')
            axes[0, 0].set_ylabel('Growth Rate (%)')
            axes[0, 0].grid(True, alpha=0.3)
        
        # Transactions growth rate
        if 'transactions_growth_rate' in df.columns:
            axes[0, 1].plot(df['date'], df['transactions_growth_rate'], linewidth=2, color='green')
            axes[0, 1].axhline(y=0, color='black', linestyle='--', alpha=0.5)
            axes[0, 1].set_title('Transactions Daily Growth Rate (%)')
            axes[0, 1].set_xlabel('Date')
            axes[0, 1].set_ylabel('Growth Rate (%)')
            axes[0, 1].grid(True, alpha=0.3)
        
        # TVL growth rate
        if 'tvl_usd_growth_rate' in df.columns:
            axes[1, 0].plot(df['date'], df['tvl_usd_growth_rate'], linewidth=2, color='red')
            axes[1, 0].axhline(y=0, color='black', linestyle='--', alpha=0.5)
            axes[1, 0].set_title('TVL Daily Growth Rate (%)')
            axes[1, 0].set_xlabel('Date')
            axes[1, 0].set_ylabel('Growth Rate (%)')
            axes[1, 0].grid(True, alpha=0.3)
        
        # Moving averages
        if 'active_addresses_ma_7' in df.columns and 'active_addresses_ma_30' in df.columns:
            axes[1, 1].plot(df['date'], df['active_addresses'], linewidth=1, color='gray', alpha=0.5, label='Daily')
            axes[1, 1].plot(df['date'], df['active_addresses_ma_7'], linewidth=2, color='blue', label='7-day MA')
            axes[1, 1].plot(df['date'], df['active_addresses_ma_30'], linewidth=2, color='red', label='30-day MA')
            axes[1, 1].set_title('Active Addresses - Moving Averages')
            axes[1, 1].set_xlabel('Date')
            axes[1, 1].set_ylabel('Count')
            axes[1, 1].legend()
            axes[1, 1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(os.path.join(output_dir, 'growth_rates.png'), dpi=300, bbox_inches='tight')
        plt.close()
    
    def _plot_correlation_heatmap(self, correlation_data: Dict[str, Dict[str, float]], output_dir: str):
        """Plot correlation heatmap"""
        corr_df = pd.DataFrame(correlation_data)
        
        plt.figure(figsize=(10, 8))
        sns.heatmap(corr_df, annot=True, cmap='coolwarm', center=0, square=True, 
                   fmt='.2f', cbar_kws={'shrink': 0.8})
        plt.title('Metric Correlation Matrix', fontsize=16, fontweight='bold')
        plt.tight_layout()
        plt.savefig(os.path.join(output_dir, 'correlation_heatmap.png'), dpi=300, bbox_inches='tight')
        plt.close()
    
    def _plot_anomalies(self, df: pd.DataFrame, output_dir: str):
        """Plot anomaly detection results"""
        fig, axes = plt.subplots(2, 2, figsize=(15, 10))
        fig.suptitle('Anomaly Detection in Base L2 Metrics', fontsize=16, fontweight='bold')
        
        # Check for anomaly columns
        anomaly_cols = [col for col in df.columns if col.endswith('_is_anomaly')]
        
        if 'active_addresses_is_anomaly' in df.columns:
            ax = axes[0, 0]
            normal_data = df[~df['active_addresses_is_anomaly']]['active_addresses']
            anomaly_data = df[df['active_addresses_is_anomaly']]['active_addresses']
            
            ax.plot(df['date'], df['active_addresses'], linewidth=1, color='blue', alpha=0.7, label='Normal')
            if len(anomaly_data) > 0:
                ax.scatter(df[df['active_addresses_is_anomaly']]['date'], anomaly_data, 
                          color='red', s=100, label='Anomaly', zorder=5)
            ax.set_title('Active Addresses - Anomalies')
            ax.set_xlabel('Date')
            ax.set_ylabel('Count')
            ax.legend()
            ax.grid(True, alpha=0.3)
        
        if 'transactions_is_anomaly' in df.columns:
            ax = axes[0, 1]
            normal_data = df[~df['transactions_is_anomaly']]['transactions']
            anomaly_data = df[df['transactions_is_anomaly']]['transactions']
            
            ax.plot(df['date'], df['transactions'], linewidth=1, color='green', alpha=0.7, label='Normal')
            if len(anomaly_data) > 0:
                ax.scatter(df[df['transactions_is_anomaly']]['date'], anomaly_data, 
                          color='red', s=100, label='Anomaly', zorder=5)
            ax.set_title('Transactions - Anomalies')
            ax.set_xlabel('Date')
            ax.set_ylabel('Count')
            ax.legend()
            ax.grid(True, alpha=0.3)
        
        if 'tvl_usd_is_anomaly' in df.columns:
            ax = axes[1, 0]
            normal_data = df[~df['tvl_usd_is_anomaly']]['tvl_usd']
            anomaly_data = df[df['tvl_usd_is_anomaly']]['tvl_usd']
            
            ax.plot(df['date'], df['tvl_usd'], linewidth=1, color='red', alpha=0.7, label='Normal')
            if len(anomaly_data) > 0:
                ax.scatter(df[df['tvl_usd_is_anomaly']]['date'], anomaly_data, 
                          color='red', s=100, label='Anomaly', zorder=5)
            ax.set_title('TVL - Anomalies')
            ax.set_xlabel('Date')
            ax.set_ylabel('USD')
            ax.legend()
            ax.grid(True, alpha=0.3)
        
        # Summary statistics
        ax = axes[1, 1]
        ax.axis('off')
        
        anomaly_summary = []
        for col in anomaly_cols:
            if col in df.columns:
                total_anomalies = df[col].sum()
                anomaly_summary.append(f"{col.replace('_is_anomaly', '').replace('_', ' ').title()}: {total_anomalies}")
        
        summary_text = "Anomaly Summary:\n\n" + "\n".join(anomaly_summary)
        ax.text(0.1, 0.9, summary_text, transform=ax.transAxes, fontsize=12, 
                verticalalignment='top', bbox=dict(boxstyle='round', facecolor='lightblue', alpha=0.8))
        
        plt.tight_layout()
        plt.savefig(os.path.join(output_dir, 'anomaly_detection.png'), dpi=300, bbox_inches='tight')
        plt.close()
    
    def generate_report(self, df: pd.DataFrame):
        """Generate comprehensive analysis report"""
        if df.empty:
            logger.warning("No data for report generation")
            return
        
        # Perform analyses
        growth_df = self.calculate_growth_rates(df)
        corr_data = self.correlation_analysis(df)
        trends = self.trend_analysis(df)
        anomaly_df = self.detect_anomalies(df)
        
        # Generate visualizations
        self.generate_visualizations(df)
        
        # Create report
        report_path = os.path.join(self.output_dir, "trend_analysis_report.md")
        
        with open(report_path, 'w') as f:
            f.write("# Base L2 Ecosystem Trend Analysis Report\n\n")
            f.write(f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Analysis Period: {df['date'].min().strftime('%Y-%m-%d')} to {df['date'].max().strftime('%Y-%m-%d')}\n\n")
            
            # Summary statistics
            f.write("## Summary Statistics\n\n")
            f.write("| Metric | Current Value | 7-day Average | 30-day Average | Growth Rate |\n")
            f.write("|--------|---------------|---------------|----------------|-------------|\n")
            
            for col in ['active_addresses', 'transactions', 'tvl_usd']:
                if col in df.columns:
                    current = df[col].iloc[-1]
                    ma7 = growth_df[f'{col}_ma_7'].iloc[-1] if f'{col}_ma_7' in growth_df.columns else 'N/A'
                    ma30 = growth_df[f'{col}_ma_30'].iloc[-1] if f'{col}_ma_30' in growth_df.columns else 'N/A'
                    growth = growth_df[f'{col}_growth_rate'].iloc[-1] if f'{col}_growth_rate' in growth_df.columns else 'N/A'
                    
                    f.write(f"| {col.replace('_', ' ').title()} | {current:,.0f} | {ma7:,.0f} | {ma30:,.0f} | {growth:.1f}% |\n")
            
            f.write("\n")
            
            # Trend analysis
            f.write("## Trend Analysis\n\n")
            if trends:
                f.write("| Metric | Direction | R² | Significance |\n")
                f.write("|--------|-----------|----|--------------|\n")
                
                for metric, trend in trends.items():
                    f.write(f"| {metric.replace('_', ' ').title()} | {trend['direction']} | {trend['r_squared']:.3f} | {trend['significance']} |\n")
                
                f.write("\n")
            
            # Correlation analysis
            if corr_data and corr_data.get('significant_correlations'):
                f.write("## Significant Correlations\n\n")
                f.write("| Variable 1 | Variable 2 | Correlation | Strength | P-value |\n")
                f.write("|------------|------------|-------------|----------|---------|\n")
                
                for corr in corr_data['significant_correlations']:
                    f.write(f"| {corr['variable1'].replace('_', ' ').title()} | {corr['variable2'].replace('_', ' ').title()} | {corr['correlation']:.3f} | {corr['strength']} | {corr['p_value']:.4f} |\n")
                
                f.write("\n")
            
            # Anomaly detection
            if anomaly_df is not None:
                f.write("## Anomaly Detection\n\n")
                anomaly_cols = [col for col in anomaly_df.columns if col.endswith('_is_anomaly')]
                
                for col in anomaly_cols:
                    if col in anomaly_df.columns:
                        total_anomalies = anomaly_df[col].sum()
                        f.write(f"- **{col.replace('_is_anomaly', '').replace('_', ' ').title()}:** {total_anomalies} anomalies detected\n")
                
                f.write("\n")
            
            # Key insights
            f.write("## Key Insights\n\n")
            
            # Generate insights based on analysis
            insights = []
            
            if trends and 'active_addresses' in trends:
                if trends['active_addresses']['direction'] == 'Increasing':
                    insights.append("📈 Active addresses show strong growth trend, indicating increasing user adoption")
                elif trends['active_addresses']['direction'] == 'Decreasing':
                    insights.append("📉 Active addresses show declining trend, suggesting potential user retention issues")
            
            if trends and 'transactions' in trends:
                if trends['transactions']['direction'] == 'Increasing':
                    insights.append("💰 Transaction volume is growing, indicating increased ecosystem activity")
                elif trends['transactions']['direction'] == 'Decreasing':
                    insights.append("📊 Transaction volume is declining, suggesting reduced network usage")
            
            if trends and 'tvl_usd' in trends:
                if trends['tvl_usd']['direction'] == 'Increasing':
                    insights.append("💎 TVL is increasing, showing growing confidence in the ecosystem")
                elif trends['tvl_usd']['direction'] == 'Decreasing':
                    insights.append("💰 TVL is declining, indicating potential capital outflows")
            
            if corr_data and corr_data.get('significant_correlations'):
                insights.append("🔗 Strong correlations detected between metrics, suggesting coordinated ecosystem growth")
            
            if anomaly_df is not None:
                total_anomalies = sum([1 for col in anomaly_df.columns if col.endswith('_is_anomaly') and col in anomaly_df.columns])
                if total_anomalies > 0:
                    insights.append("⚠️ Anomalies detected in recent data, warranting further investigation")
            
            for insight in insights:
                f.write(f"{insight}\n")
            
            f.write("\n")
            
            # Recommendations
            f.write("## Recommendations\n\n")
            f.write("1. **Monitor Growth Trends**: Continue tracking active addresses and transaction growth\n")
            f.write("2. **Analyze Anomalies**: Investigate periods of unusual activity\n")
            f.write("3. **Correlation Studies**: Understand relationships between different metrics\n")
            f.write("4. **Competitive Benchmarking**: Compare with other L2 solutions\n")
            f.write("5. **Ecosystem Development**: Focus on areas showing strong growth potential\n")
        
        logger.info(f"Generated trend analysis report: {report_path}")

def main():
    """Main function to run trend analysis"""
    analyzer = BaseTrendAnalyzer()
    
    # Load data
    df = analyzer.load_data()
    
    if not df.empty:
        # Generate analysis and report
        analyzer.generate_report(df)
        logger.info("Trend analysis completed successfully")
    else:
        logger.warning("No data available for analysis")

if __name__ == "__main__":
    main()