#!/usr/bin/env python3
"""
E-Commerce Application - Start Script
Simple script to run the E-Commerce application
"""

import os
import sys
import subprocess
from pathlib import Path

def check_python_version():
    """Check if Python version is compatible"""
    if sys.version_info < (3, 8):
        print("❌ Python 3.8 or higher is required")
        print(f"Current version: {sys.version}")
        return False
    print(f"✅ Python {sys.version.split()[0]} detected")
    return True

def create_database():
    """Create database if it doesn't exist"""
    try:
        import pymysql
        connection = pymysql.connect(
            host='localhost',
            user='root',
            password='',
            charset='utf8mb4'
        )
        with connection.cursor() as cursor:
            cursor.execute("CREATE DATABASE IF NOT EXISTS ecommerce_db")
            print("✅ Database 'ecommerce_db' created/verified")
        connection.close()
        return True
    except Exception as e:
        print(f"❌ Failed to create database: {e}")
        return False

def setup_database():
    """Setup database with sample data"""
    print("🗄️ Setting up database...")
    try:
        # Create database first
        if not create_database():
            return False
            
        from app import create_tables
        create_tables()
        print("✅ Database setup completed")
        return True
    except Exception as e:
        print(f"⚠️ Database setup failed: {e}")
        print("Make sure Laragon MySQL is running")
        return False

def start_application():
    """Start the Flask application"""
    print("\n🚀 Starting E-Commerce Application...")
    print("=" * 60)
    print("🌐 Application URL: http://localhost:5000")
    print("👤 Admin Login: admin/admin123")
    print("👤 User Login: testuser/test123")
    print("=" * 60)
    print("Press Ctrl+C to stop the application")
    print("=" * 60)
    
    try:
        from run import main
        main()
    except KeyboardInterrupt:
        print("\n👋 Application stopped by user")
    except Exception as e:
        print(f"❌ Error starting application: {e}")
        print("\nTroubleshooting:")
        print("1. Make sure Laragon is running")
        print("2. Start MySQL service in Laragon")
        print("3. Check your database configuration in app.py")

def main():
    """Main function"""
    print("🛒 E-Commerce Application")
    print("=" * 60)
    
    # Check Python version
    if not check_python_version():
        sys.exit(1)
    
    # Setup database
    setup_database()
    
    # Start application
    start_application()

if __name__ == '__main__':
    main()
