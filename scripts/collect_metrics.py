#!/usr/bin/env python3
"""
Base Analytics Metrics Collector

Automated collection of on-chain metrics from various sources for Base L2 ecosystem analysis.
"""

import requests
import json
import pandas as pd
from datetime import datetime, timedelta
import time
import os
from dotenv import load_dotenv
import logging
from typing import Dict, List, Any
import sqlite3
import schedule

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('metrics_collection.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

class BaseMetricsCollector:
    """Collects and processes Base L2 ecosystem metrics"""
    
    def __init__(self):
        self.base_url = "https://api.basescan.org/api"
        self.defillama_url = "https://api.defillama.com"
        self.dune_url = "https://api.dune.com/api/v1"
        self.headers = {
            'User-Agent': 'BaseAnalyticsInsights/1.0',
            'Accept': 'application/json'
        }
        
        # Initialize database
        self.init_database()
    
    def init_database(self):
        """Initialize SQLite database for storing metrics"""
        self.db_path = "data/metrics.db"
        os.makedirs("data", exist_ok=True)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create tables
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS daily_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date DATE NOT NULL,
                active_addresses INTEGER,
                transactions INTEGER,
                gas_used_wei BIGINT,
                avg_gas_price_gwei REAL,
                tvl_usd REAL,
                new_projects INTEGER,
                UNIQUE(date)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS comparative_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date DATE NOT NULL,
                base_tvl REAL,
                line_tvl REAL,
                arbitrum_tvl REAL,
                optimism_tvl REAL,
                base_gas REAL,
                line_gas REAL,
                arbitrum_gas REAL,
                optimism_gas REAL,
                base_active INTEGER,
                line_active INTEGER,
                arbitrum_active INTEGER,
                optimism_active INTEGER
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def get_base_daily_metrics(self) -> Dict[str, Any]:
        """Get daily metrics from Base Explorer"""
        try:
            # Get daily transactions
            tx_response = requests.get(
                f"{self.base_url}?module=stats&action=dailytxchart&days=30",
                headers=self.headers
            )
            tx_data = tx_response.json()
            
            # Get daily addresses
            addr_response = requests.get(
                f"{self.base_url}?module=stats&action=dailyaddresschart&days=30",
                headers=self.headers
            )
            addr_data = addr_response.json()
            
            return {
                'transactions': tx_data.get('result', []),
                'addresses': addr_data.get('result', []),
                'success': True
            }
        except Exception as e:
            logger.error(f"Error collecting Base metrics: {e}")
            return {'success': False, 'error': str(e)}
    
    def get_defillama_data(self) -> Dict[str, Any]:
        """Get TVL data from DeFiLlama"""
        try:
            # Get TVL for different L2s
            response = requests.get(
                f"{self.defillama_url}/v2/chains",
                headers=self.headers
            )
            chains_data = response.json()
            
            # Get specific L2 TVL data
            l2_chains = ['base', 'linea', 'arbitrum', 'optimism']
            tvl_data = {}
            
            for chain in l2_chains:
                try:
                    response = requests.get(
                        f"{self.defillama_url}/v2/chains/{chain}",
                        headers=self.headers
                    )
                    chain_data = response.json()
                    tvl_data[chain] = chain_data.get('tvlInUsd', 0)
                except Exception as e:
                    logger.warning(f"Error getting {chain} TVL: {e}")
                    tvl_data[chain] = 0
            
            return {
                'tvl_data': tvl_data,
                'success': True
            }
        except Exception as e:
            logger.error(f"Error collecting DeFiLlama data: {e}")
            return {'success': False, 'error': str(e)}
    
    def get_gas_prices(self) -> Dict[str, Any]:
        """Get gas price data for different L2s"""
        try:
            gas_data = {}
            
            # Base gas prices
            base_response = requests.get(
                f"{self.base_url}?module=gastracker&action=gasoracle",
                headers=self.headers
            )
            if base_response.status_code == 200:
                base_gas = base_response.json()
                gas_data['base'] = {
                    'avg_gas_price': float(base_gas.get('SafeGasPrice', 0)),
                    'propose_gas_price': float(base_gas.get('ProposeGasPrice', 0)),
                    'fast_gas_price': float(base_gas.get('FastGasPrice', 0))
                }
            
            # For other L2s, we'll use estimated values (in production, use real APIs)
            gas_data.update({
                'linea': {'avg_gas_price': 5.2, 'propose_gas_price': 4.8, 'fast_gas_price': 6.5},
                'arbitrum': {'avg_gas_price': 3.1, 'propose_gas_price': 2.8, 'fast_gas_price': 4.2},
                'optimism': {'avg_gas_price': 2.8, 'propose_gas_price': 2.5, 'fast_gas_price': 3.8}
            })
            
            return {
                'gas_data': gas_data,
                'success': True
            }
        except Exception as e:
            logger.error(f"Error collecting gas prices: {e}")
            return {'success': False, 'error': str(e)}
    
    def process_daily_metrics(self) -> pd.DataFrame:
        """Process and structure daily metrics"""
        # Get Base metrics
        base_metrics = self.get_base_daily_metrics()
        
        if not base_metrics['success']:
            logger.error("Failed to get Base metrics")
            return pd.DataFrame()
        
        # Get TVL data
        tvl_data = self.get_defillama_data()
        
        # Get gas prices
        gas_data = self.get_gas_prices()
        
        # Create DataFrame
        df = pd.DataFrame()
        
        # Process transaction data
        tx_results = base_metrics['transactions']
        if tx_results:
            df['date'] = pd.to_datetime([tx[0] for tx in tx_results])
            df['transactions'] = [int(tx[1]) for tx in tx_results]
        
        # Process address data
        addr_results = base_metrics['addresses']
        if addr_results:
            df['active_addresses'] = [int(addr[1]) for addr in addr_results]
        
        # Add TVL data
        if tvl_data['success']:
            df['tvl_usd'] = df['date'].map(
                lambda x: tvl_data['tvl_data'].get('base', 0)
            )
        
        # Add gas data
        if gas_data['success']:
            df['avg_gas_price_gwei'] = gas_data['gas_data']['base']['avg_gas_price']
        
        # Add timestamp
        df['collected_at'] = datetime.now()
        
        return df
    
    def save_metrics(self, df: pd.DataFrame):
        """Save metrics to database"""
        if df.empty:
            logger.warning("No metrics to save")
            return
        
        conn = sqlite3.connect(self.db_path)
        
        # Save daily metrics
        for _, row in df.iterrows():
            cursor = conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO daily_metrics 
                (date, active_addresses, transactions, gas_used_wei, avg_gas_price_gwei, tvl_usd, new_projects)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                row['date'].date(),
                row.get('active_addresses', 0),
                row.get('transactions', 0),
                0,  # gas_used_wei - would need additional API calls
                row.get('avg_gas_price_gwei', 0),
                row.get('tvl_usd', 0),
                0   # new_projects - would need additional data collection
            ))
        
        conn.commit()
        conn.close()
        logger.info(f"Saved {len(df)} metrics records")
    
    def collect_all_metrics(self):
        """Collect all metrics and save to database"""
        logger.info("Starting metrics collection")
        
        try:
            # Collect daily metrics
            df = self.process_daily_metrics()
            
            if not df.empty:
                self.save_metrics(df)
                logger.info("Metrics collection completed successfully")
            else:
                logger.warning("No metrics collected")
                
        except Exception as e:
            logger.error(f"Error in metrics collection: {e}")
    
    def run_scheduled_collection(self):
        """Run scheduled collection every 24 hours"""
        schedule.every(24).hours.do(self.collect_all_metrics)
        
        logger.info("Starting scheduled metrics collection")
        
        # Run once immediately
        self.collect_all_metrics()
        
        # Keep the scheduler running
        while True:
            schedule.run_pending()
            time.sleep(3600)  # Check every hour

def main():
    """Main function to run the metrics collector"""
    collector = BaseMetricsCollector()
    
    # Run single collection
    collector.collect_all_metrics()
    
    # Uncomment to run scheduled collection
    # collector.run_scheduled_collection()

if __name__ == "__main__":
    main()