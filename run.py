#!/usr/bin/env python3
"""
E-Commerce Application Runner
"""

import os
from app import app, db
from models import User, Product, Category, Order, OrderItem

def create_tables():
    """Create database tables"""
    with app.app_context():
        db.create_all()
        print("Database tables created successfully!")

def create_sample_data():
    """Create minimal data for testing"""
    with app.app_context():
        # Check if admin user exists
        admin = User.query.filter_by(username='admin').first()
        if not admin:
            admin = User(username='admin', email='admin@example.com', role='admin')
            admin.set_password('admin123')
            db.session.add(admin)
            print("Admin user created: admin/admin123")
        
        db.session.commit()
        print("Database ready for use!")

def main():
    """Main function to run the application"""
    print("Starting E-Commerce Application...")
    
    # Create tables
    create_tables()
    
    # Create minimal data
    create_sample_data()
    
    # Run the application
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_ENV') == 'development'
    
    print(f"Application running on http://localhost:{port}")
    print("Admin credentials: admin/admin123")
    
    app.run(host='0.0.0.0', port=port, debug=debug)

if __name__ == '__main__':
    main()
