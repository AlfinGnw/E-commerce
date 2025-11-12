from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from werkzeug.utils import secure_filename
import uuid
from flask_sqlalchemy import SQLAlchemy
# from flask_migrate import Migrate
from models import db, User, Product, Category, Order, OrderItem, ProductVariation, UserAddress, Cart, ProductReview
import os
from functools import wraps
import jwt
import json
from datetime import datetime, timedelta

app = Flask(__name__)

# Configuration
app.config['SECRET_KEY'] = 'your-secret-key-change-this-in-production'
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:@localhost/ecommerce_db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = os.path.join('static', 'uploads')
ALLOWED_IMAGE_EXTENSIONS = { 'png', 'jpg', 'jpeg', 'gif', 'webp' }

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_IMAGE_EXTENSIONS

# Initialize database
db.init_app(app)
# migrate = Migrate(app, db)

# JWT Authentication decorator
def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization')
        
        if not token:
            return jsonify({'message': 'Token is missing!'}), 401
        
        try:
            if token.startswith('Bearer '):
                token = token[7:]
            data = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
            current_user = User.query.get(data['user_id'])
            if not current_user:
                return jsonify({'message': 'User not found!'}), 401
        except jwt.ExpiredSignatureError:
            return jsonify({'message': 'Token has expired!'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'message': 'Token is invalid!'}), 401
        except Exception:
            return jsonify({'message': 'Token is invalid!'}), 401
        
        return f(current_user, *args, **kwargs)
    return decorated

# Routes
@app.route('/')
def index():
    # Get search parameter
    search = request.args.get('search', '')
    
    # Filter products based on search query
    if search:
        products = Product.query.filter(
            Product.is_active == True,
            (Product.name.contains(search) | 
             Product.description.contains(search))
        ).all()
    else:
        products = Product.query.filter_by(is_active=True).all()
    
    # Get all categories for dynamic display
    categories = Category.query.all()
    return render_template('index.html', products=products, categories=categories, search_query=search)

@app.route('/login')
def login_page():
    return render_template('login.html')

@app.route('/register')
def register_page():
    return render_template('register.html')

@app.route('/login', methods=['POST'])
def login():
    try:
        data = request.get_json()
        if not data:
            return jsonify({'message': 'No JSON data provided'}), 400
            
        username = data.get('username')
        password = data.get('password')
        
        if not username or not password:
            return jsonify({'message': 'Username and password required'}), 400
        
        user = User.query.filter_by(username=username).first()
        
        if not user:
            return jsonify({'message': 'User not found'}), 401
        
        if not user.check_password(password):
            return jsonify({'message': 'Invalid password'}), 401
        
        token = user.generate_token()
        return jsonify({
            'message': 'Login successful',
            'token': token,
            'user': user.to_dict()
        })
    except Exception as e:
        return jsonify({'message': f'Login error: {str(e)}'}), 500

@app.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    username = data.get('username')
    email = data.get('email')
    password = data.get('password')
    role = data.get('role', 'user')
    
    if not username or not email or not password:
        return jsonify({'message': 'All fields required'}), 400
    
    if User.query.filter_by(username=username).first():
        return jsonify({'message': 'Username already exists'}), 400
    
    if User.query.filter_by(email=email).first():
        return jsonify({'message': 'Email already exists'}), 400
    
    user = User(username=username, email=email, role=role)
    user.set_password(password)
    
    try:
        db.session.add(user)
        db.session.commit()
        return jsonify({'message': 'User created successfully'})
    except Exception as e:
        return jsonify({'message': 'Error creating user'}), 500

@app.route('/admin')
def admin_dashboard():
    return render_template('admin/index.html')

@app.route('/admin/variations')
def admin_variations():
    return render_template('admin/variations.html')

@app.route('/users')
def user_dashboard():
    # Get search parameter
    search = request.args.get('search', '')
    
    # Filter products based on search query
    if search:
        products = Product.query.filter(
            Product.is_active == True,
            (Product.name.contains(search) | 
             Product.description.contains(search))
        ).all()
    else:
        products = Product.query.filter_by(is_active=True).all()
    
    # Get all categories for dynamic display
    categories = Category.query.all()
    return render_template('users/index.html', products=products, categories=categories, search_query=search)

@app.route('/cart')
def cart_page():
    return render_template('users/cart.html')

# API Routes for Admin
@app.route('/api/admin/dashboard')
@token_required
def admin_dashboard_data(current_user):
    if current_user.role != 'admin':
        return jsonify({'message': 'Access denied'}), 403
    
    # Get dashboard statistics
    total_users = User.query.count()
    total_products = Product.query.count()
    total_orders = Order.query.count()
    total_revenue = db.session.query(db.func.sum(Order.total_amount)).filter(Order.status == 'delivered').scalar() or 0
    
    # Recent orders
    recent_orders = Order.query.order_by(Order.created_at.desc()).limit(10).all()
    
    # Top products
    top_products = db.session.query(
        Product.name,
        db.func.sum(OrderItem.quantity).label('total_sold')
    ).join(OrderItem).join(Order).group_by(Product.id).order_by(db.desc('total_sold')).limit(5).all()
    
    # Sales overview (last 7 days)
    from datetime import datetime, timedelta
    today = datetime.utcnow().date()
    days = [today - timedelta(days=i) for i in range(6, -1, -1)]
    labels = [d.strftime('%d %b') for d in days]
    revenue_series = []
    orders_series = []
    for d in days:
        start = datetime(d.year, d.month, d.day)
        end = start + timedelta(days=1)
        day_orders = Order.query.filter(Order.created_at >= start, Order.created_at < end, Order.status.in_(['shipped','delivered','processing'])).all()
        revenue_series.append(float(sum(o.total_amount for o in day_orders if o.status in ('shipped','delivered'))))
        orders_series.append(int(len(day_orders)))

    return jsonify({
        'stats': {
            'total_users': total_users,
            'total_products': total_products,
            'total_orders': total_orders,
            'total_revenue': float(total_revenue)
        },
        'recent_orders': [order.to_dict() for order in recent_orders],
        'top_products': [{'name': p[0], 'total_sold': p[1]} for p in top_products],
        'sales_overview': {
            'labels': labels,
            'revenue': revenue_series,
            'orders': orders_series
        }
    })

@app.route('/api/admin/sales-report')
@token_required
def admin_sales_report(current_user):
    if current_user.role != 'admin':
        return jsonify({'message': 'Access denied'}), 403
    
    try:
        # Get sales data per product
        sales_data = db.session.query(
            Product.id,
            Product.name,
            Category.name.label('category_name'),
            Product.price,
            Product.stock,
            db.func.coalesce(db.func.sum(OrderItem.quantity), 0).label('total_sold'),
            db.func.coalesce(db.func.sum(OrderItem.quantity * OrderItem.price), 0).label('total_revenue')
        ).outerjoin(OrderItem, Product.id == OrderItem.product_id)\
         .outerjoin(Order, OrderItem.order_id == Order.id)\
         .outerjoin(Category, Product.category_id == Category.id)\
         .filter(db.or_(Order.status.in_(['delivered', 'shipped']), Order.status.is_(None)))\
         .group_by(Product.id, Product.name, Category.name, Product.price, Product.stock)\
         .order_by(db.desc('total_sold')).all()
        
        report_data = []
        for i, item in enumerate(sales_data, 1):
            report_data.append({
                'no': i,
                'product_id': item.id,
                'product_name': item.name,
                'category_name': item.category_name or 'Tidak ada kategori',
                'price': float(item.price),
                'total_sold': int(item.total_sold),
                'total_revenue': float(item.total_revenue),
                'stock_remaining': int(item.stock or 0)
            })
        
        return jsonify({
            'success': True,
            'data': report_data
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

# User Management CRUD
@app.route('/api/admin/users', methods=['GET', 'POST'])
@token_required
def admin_users_crud(current_user):
    if current_user.role != 'admin':
        return jsonify({'message': 'Access denied'}), 403
    
    if request.method == 'GET':
        users = User.query.all()
        return jsonify([user.to_dict() for user in users])
    
    elif request.method == 'POST':
        data = request.get_json()
        username = data.get('username')
        email = data.get('email')
        password = data.get('password')
        role = data.get('role', 'user')
        
        if not username or not email or not password:
            return jsonify({'message': 'Username, email, and password are required'}), 400
        
        if User.query.filter_by(username=username).first():
            return jsonify({'message': 'Username already exists'}), 400
        
        if User.query.filter_by(email=email).first():
            return jsonify({'message': 'Email already exists'}), 400
        
        user = User(username=username, email=email, role=role)
        user.set_password(password)
        
        try:
            db.session.add(user)
            db.session.commit()
            return jsonify({'message': 'User created successfully', 'user': user.to_dict()})
        except Exception as e:
            db.session.rollback()
            return jsonify({'message': 'Error creating user'}), 500

@app.route('/api/admin/users/<int:user_id>', methods=['GET', 'PUT', 'DELETE'])
@token_required
def admin_user_detail(current_user, user_id):
    if current_user.role != 'admin':
        return jsonify({'message': 'Access denied'}), 403
    
    user = User.query.get_or_404(user_id)
    
    if request.method == 'GET':
        return jsonify(user.to_dict())
    
    if request.method == 'PUT':
        data = request.get_json()
        
        # Update username if provided and not duplicate
        if 'username' in data and data['username'] != user.username:
            if User.query.filter_by(username=data['username']).first():
                return jsonify({'message': 'Username already exists'}), 400
            user.username = data['username']
        
        # Update email if provided and not duplicate
        if 'email' in data and data['email'] != user.email:
            if User.query.filter_by(email=data['email']).first():
                return jsonify({'message': 'Email already exists'}), 400
            user.email = data['email']
        
        # Update role if provided
        if 'role' in data:
            user.role = data['role']
        
        # Update password if provided
        if 'password' in data and data['password']:
            user.set_password(data['password'])
        
        # Update active status if provided
        if 'is_active' in data:
            user.is_active = data['is_active']
        
        try:
            db.session.commit()
            return jsonify({'message': 'User updated successfully', 'user': user.to_dict()})
        except Exception as e:
            db.session.rollback()
            return jsonify({'message': 'Error updating user'}), 500
    
    elif request.method == 'DELETE':
        try:
            db.session.delete(user)
            db.session.commit()
            return jsonify({'message': 'User deleted successfully'})
        except Exception as e:
            db.session.rollback()
            return jsonify({'message': 'Error deleting user'}), 500

# Product Management CRUD
@app.route('/api/admin/products', methods=['GET', 'POST'])
@token_required
def admin_products_crud(current_user):
    if current_user.role != 'admin':
        return jsonify({'message': 'Access denied'}), 403
    
    if request.method == 'GET':
        search = request.args.get('search', '')
        if search:
            products = Product.query.filter(
                Product.name.contains(search) | 
                Product.description.contains(search)
            ).all()
        else:
            products = Product.query.all()
        return jsonify([product.to_dict() for product in products])
    
    elif request.method == 'POST':
        # Support multipart/form-data (file upload) and JSON as fallback
        if request.content_type and 'multipart/form-data' in request.content_type:
            form = request.form
            name = form.get('name')
            description = form.get('description', '')
            # Coerce numeric and boolean values
            try:
                price = float(form.get('price')) if form.get('price') is not None else None
            except Exception:
                price = None
            try:
                stock = int(form.get('stock')) if form.get('stock') not in (None, '') else 0
            except Exception:
                stock = 0
            try:
                category_id = int(form.get('category_id')) if form.get('category_id') is not None else None
            except Exception:
                category_id = None
            is_active_val = form.get('is_active')
            is_active = True if str(is_active_val).lower() in ('true', '1', 'on', 'yes') else False
            image_file = request.files.get('image')
            image_url = ''
            if image_file and image_file.filename and allowed_file(image_file.filename):
                filename = secure_filename(image_file.filename)
                unique_name = f"{uuid.uuid4().hex}_{filename}"
                os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
                image_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_name)
                image_file.save(image_path)
                image_url = f"/static/uploads/{unique_name}"
        else:
            data = request.get_json() or {}
            name = data.get('name')
            description = data.get('description', '')
            price = float(data.get('price')) if data.get('price') is not None else None
            stock = int(data.get('stock') or 0)
            category_id = int(data.get('category_id')) if data.get('category_id') is not None else None
            is_active = bool(data.get('is_active')) if 'is_active' in data else True
            image_url = data.get('image_url', '')
        
        if not name or not price or not category_id:
            return jsonify({'message': 'Name, price, and category are required'}), 400
        
        if Product.query.filter_by(name=name).first():
            return jsonify({'message': 'Product name already exists'}), 400
        
        product = Product(
            name=name,
            description=description,
            price=price,
            stock=stock,
            category_id=category_id,
            image_url=image_url
        )
        # set active flag if available
        try:
            product.is_active = is_active
        except Exception:
            pass
        
        try:
            db.session.add(product)
            db.session.commit()
            return jsonify({'message': 'Product created successfully', 'product': product.to_dict(), 'product_id': product.id})
        except Exception as e:
            db.session.rollback()
            return jsonify({'message': 'Error creating product'}), 500

@app.route('/api/admin/products/<int:product_id>', methods=['GET', 'PUT', 'DELETE'])
@token_required
def admin_product_detail(current_user, product_id):
    if current_user.role != 'admin':
        return jsonify({'message': 'Access denied'}), 403
    
    product = Product.query.get_or_404(product_id)
    
    if request.method == 'GET':
        return jsonify(product.to_dict())
    
    if request.method == 'PUT':
        # Support multipart/form-data (file upload) and JSON as fallback
        if request.content_type and 'multipart/form-data' in request.content_type:
            form = request.form
            data = form
            new_image_file = request.files.get('image')
        else:
            data = request.get_json() or {}
            new_image_file = None
        
        if 'name' in data:
            if data['name'] != product.name and Product.query.filter_by(name=data['name']).first():
                return jsonify({'message': 'Product name already exists'}), 400
            product.name = data['name']
        
        if 'description' in data:
            product.description = data['description']
        
        if 'price' in data:
            try:
                product.price = float(data['price']) if data['price'] not in (None, '') else product.price
            except Exception:
                pass
        
        if 'stock' in data:
            try:
                product.stock = int(data['stock'])
            except Exception:
                pass
        
        if 'category_id' in data:
            try:
                product.category_id = int(data['category_id'])
            except Exception:
                pass
        
        # Handle image update
        if new_image_file and new_image_file.filename and allowed_file(new_image_file.filename):
            filename = secure_filename(new_image_file.filename)
            unique_name = f"{uuid.uuid4().hex}_{filename}"
            os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
            image_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_name)
            new_image_file.save(image_path)
            product.image_url = f"/static/uploads/{unique_name}"
        elif 'image_url' in data:
            # Allow setting image_url via JSON if provided
            product.image_url = data['image_url']
        
        if 'is_active' in data:
            product.is_active = True if str(data['is_active']).lower() in ('true', '1', 'on', 'yes') else False
        
        try:
            db.session.commit()
            return jsonify({'message': 'Product updated successfully', 'product': product.to_dict()})
        except Exception as e:
            db.session.rollback()
            return jsonify({'message': 'Error updating product'}), 500
    
    elif request.method == 'DELETE':
        try:
            db.session.delete(product)
            db.session.commit()
            return jsonify({'message': 'Product deleted successfully'})
        except Exception as e:
            db.session.rollback()
            return jsonify({'message': 'Error deleting product'}), 500

# Category Management CRUD
@app.route('/api/admin/categories', methods=['GET', 'POST'])
@token_required
def admin_categories_crud(current_user):
    if current_user.role != 'admin':
        return jsonify({'message': 'Access denied'}), 403
    
    if request.method == 'GET':
        categories = Category.query.all()
        return jsonify([category.to_dict() for category in categories])
    
    elif request.method == 'POST':
        data = request.get_json()
        name = data.get('name')
        description = data.get('description', '')
        
        if not name:
            return jsonify({'message': 'Category name is required'}), 400
        
        if Category.query.filter_by(name=name).first():
            return jsonify({'message': 'Category name already exists'}), 400
        
        category = Category(name=name, description=description)
        
        try:
            db.session.add(category)
            db.session.commit()
            return jsonify({'message': 'Category created successfully', 'category': category.to_dict()})
        except Exception as e:
            db.session.rollback()
            return jsonify({'message': 'Error creating category'}), 500

@app.route('/api/admin/categories/<int:category_id>', methods=['GET', 'PUT', 'DELETE'])
@token_required
def admin_category_detail(current_user, category_id):
    if current_user.role != 'admin':
        return jsonify({'message': 'Access denied'}), 403
    
    category = Category.query.get_or_404(category_id)
    
    if request.method == 'GET':
        return jsonify(category.to_dict())
    
    if request.method == 'PUT':
        data = request.get_json()
        
        if 'name' in data:
            if data['name'] != category.name and Category.query.filter_by(name=data['name']).first():
                return jsonify({'message': 'Category name already exists'}), 400
            category.name = data['name']
        
        if 'description' in data:
            category.description = data['description']
        
        try:
            db.session.commit()
            return jsonify({'message': 'Category updated successfully', 'category': category.to_dict()})
        except Exception as e:
            db.session.rollback()
            return jsonify({'message': 'Error updating category'}), 500
    
    elif request.method == 'DELETE':
        # Check if category has products
        if Product.query.filter_by(category_id=category_id).count() > 0:
            return jsonify({'message': 'Cannot delete category with existing products'}), 400
        
        try:
            db.session.delete(category)
            db.session.commit()
            return jsonify({'message': 'Category deleted successfully'})
        except Exception as e:
            db.session.rollback()
            return jsonify({'message': 'Error deleting category'}), 500

# Order Management
@app.route('/api/admin/orders')
@token_required
def admin_orders(current_user):
    if current_user.role != 'admin':
        return jsonify({'message': 'Access denied'}), 403
    
    orders = Order.query.order_by(Order.created_at.desc()).all()
    return jsonify([order.to_dict() for order in orders])

@app.route('/api/admin/orders/<int:order_id>', methods=['PUT'])
@token_required
def admin_order_detail(current_user, order_id):
    if current_user.role != 'admin':
        return jsonify({'message': 'Access denied'}), 403
    
    order = Order.query.get_or_404(order_id)
    
    data = request.get_json()
    
    if 'status' in data:
        valid_statuses = ['pending', 'processing', 'shipped', 'delivered', 'cancelled']
        if data['status'] not in valid_statuses:
            return jsonify({'message': 'Invalid status'}), 400
        order.status = data['status']
    
    if 'shipping_address' in data:
        order.shipping_address = data['shipping_address']
    
    try:
        db.session.commit()
        return jsonify({'message': 'Order updated successfully', 'order': order.to_dict()})
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': 'Error updating order'}), 500

# API Routes for Users
@app.route('/api/user/dashboard')
@token_required
def user_dashboard_data(current_user):
    user_orders = Order.query.filter_by(user_id=current_user.id).order_by(Order.created_at.desc()).all()
    return jsonify({
        'user': current_user.to_dict(),
        'orders': [order.to_dict() for order in user_orders]
    })

@app.route('/api/products')
def get_products():
    products = Product.query.filter_by(is_active=True).all()
    return jsonify([product.to_dict() for product in products])

@app.route('/debug/products')
def debug_products():
    try:
        products = Product.query.all()
        product_list = []
        for product in products:
            product_list.append({
                'id': product.id,
                'name': product.name,
                'price': product.price,
                'stock': product.stock,
                'store_name': getattr(product, 'store_name', 'N/A'),
                'store_rating': getattr(product, 'store_rating', 'N/A'),
                'rating': getattr(product, 'rating', 'N/A'),
                'sold_count': getattr(product, 'sold_count', 'N/A')
            })
        return jsonify({
            'total_products': len(product_list),
            'products': product_list
        })
    except Exception as e:
        return jsonify({'error': str(e)})

@app.route('/api/admin-products')
def get_admin_products():
    """Get all products created by admin"""
    try:
        products = Product.query.filter_by(is_active=True).all()
        return jsonify({
            'success': True,
            'total_products': len(products),
            'products': [product.to_dict() for product in products]
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })

# Product Variation Management
@app.route('/api/product/<int:product_id>/variations')
def get_product_variations(product_id):
    """Get all variations for a product"""
    try:
        variations = ProductVariation.query.filter_by(product_id=product_id).all()
        return jsonify({
            'success': True,
            'variations': [variation.to_dict() for variation in variations]
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })

@app.route('/api/product/<int:product_id>/variations', methods=['POST'])
def add_product_variation(product_id):
    """Add a new variation to a product"""
    try:
        data = request.get_json()
        
        # Validate required fields
        if not data.get('variation_name'):
            return jsonify({
                'success': False,
                'error': 'Variation name is required'
            })
        
        if not data.get('variation_options'):
            return jsonify({
                'success': False,
                'error': 'At least one option is required'
            })
        
        # Create new variation
        variation = ProductVariation(
            product_id=product_id,
            variation_name=data['variation_name'],
            variation_options=json.dumps(data['variation_options']),
            is_required=data.get('is_required', True)
        )
        
        db.session.add(variation)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'variation': variation.to_dict()
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })

# Simple checkout endpoint: creates an order with one item
@app.route('/api/checkout', methods=['POST'])
def checkout_order():
    try:
        # Support multipart form (for transfer payment proof)
        if request.content_type and 'multipart/form-data' in request.content_type:
            form = request.form
            files = request.files
            product_id = int(form.get('product_id'))
            quantity = int(form.get('quantity') or 1)
            notes = form.get('notes', '')
            payment_method = form.get('payment_method', 'COD')
            shipping_address = form.get('shipping_address', '')
            proof_file = files.get('payment_proof')
            # selected variations maybe provided as JSON string
            try:
                selected_variations = json.loads(form.get('selected_variations') or '{}')
            except Exception:
                selected_variations = {}
        else:
            data = request.get_json() or {}
            product_id = int(data.get('product_id'))
            quantity = int(data.get('quantity') or 1)
            notes = data.get('notes', '')
            payment_method = data.get('payment_method', 'COD')
            shipping_address = data.get('shipping_address', '')
            proof_file = None
            selected_variations = data.get('selected_variations') or {}

        # Identify user if token provided
        user_id_val = 1
        try:
            auth = request.headers.get('Authorization')
            if auth and auth.startswith('Bearer '):
                token = auth[7:]
                payload = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
                user_id_val = int(payload.get('user_id') or 1)
        except Exception:
            user_id_val = 1

        product = Product.query.get_or_404(product_id)
        # Validate stock before proceeding
        available = int(product.stock or 0)
        if available <= 0:
            return jsonify({'success': False, 'error': 'Produk stok habis'}), 400
        if int(quantity) > available:
            return jsonify({'success': False, 'error': 'Jumlah melebihi stok tersedia'}), 400

        total_amount = float(product.price) * quantity

        # Create order
        order = Order(
            user_id=user_id_val,
            total_amount=total_amount,
            status='processing',
            shipping_address=shipping_address,
            buyer_name=form.get('buyer_name') if request.method == 'POST' and request.content_type and 'multipart/form-data' in request.content_type else (data.get('buyer_name') if not (request.content_type and 'multipart/form-data' in request.content_type) else ''),
            phone=form.get('phone') if request.method == 'POST' and request.content_type and 'multipart/form-data' in request.content_type else (data.get('phone') if not (request.content_type and 'multipart/form-data' in request.content_type) else ''),
            payment_method=payment_method,
            notes=(form.get('notes') if request.method == 'POST' and request.content_type and 'multipart/form-data' in request.content_type else data.get('notes', ''))
        )
        db.session.add(order)
        db.session.flush()

        # Create item
        import json as _json
        item = OrderItem(
            order_id=order.id,
            product_id=product.id,
            quantity=quantity,
            price=float(product.price),
            selected_variations=_json.dumps(selected_variations) if selected_variations else None
        )
        db.session.add(item)

        # Save payment proof if transfer
        proof_url = ''
        if payment_method.lower() == 'transfer' and proof_file and proof_file.filename and allowed_file(proof_file.filename):
            filename = secure_filename(proof_file.filename)
            unique_name = f"{uuid.uuid4().hex}_{filename}"
            os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
            image_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_name)
            proof_file.save(image_path)
            proof_url = f"/static/uploads/{unique_name}"
            # persist on order
            order.payment_proof_url = proof_url

        # Decrement product stock (double-check to avoid race)
        try:
            current_stock = int(product.stock or 0)
            if current_stock < quantity:
                db.session.rollback()
                return jsonify({'success': False, 'error': 'Stok berubah, jumlah melebihi stok tersedia'}), 400
            product.stock = current_stock - quantity
            db.session.add(product)
        except Exception:
            pass

        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Order created',
            'order': {
                'id': order.id,
                'total_amount': total_amount,
                'status': order.status,
                'shipping_address': shipping_address,
                'payment_method': payment_method,
                'payment_proof_url': order.payment_proof_url or proof_url
            }
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 400

# Pesanan Saya page (user orders)
@app.route('/orders')
def orders_page():
    return render_template('users/orders.html')

@app.route('/api/variation/<int:variation_id>', methods=['PUT'])
def update_variation(variation_id):
    """Update a product variation"""
    try:
        variation = ProductVariation.query.get_or_404(variation_id)
        data = request.get_json()
        
        if 'variation_name' in data:
            variation.variation_name = data['variation_name']
        
        if 'variation_options' in data:
            variation.variation_options = json.dumps(data['variation_options'])
        
        if 'is_required' in data:
            variation.is_required = data['is_required']
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'variation': variation.to_dict()
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })

@app.route('/api/variation/<int:variation_id>', methods=['DELETE'])
def delete_variation(variation_id):
    """Delete a product variation"""
    try:
        variation = ProductVariation.query.get_or_404(variation_id)
        db.session.delete(variation)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Variation deleted successfully'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })

# User Address Management
@app.route('/api/user/addresses', methods=['GET', 'POST'])
@token_required
def user_addresses(current_user):
    """Get or create user addresses"""
    try:
        if request.method == 'GET':
            # Return addresses from database for the authenticated user only
            addresses = UserAddress.query.filter_by(user_id=current_user.id).order_by(UserAddress.created_at.desc()).all()
            return jsonify({
                'success': True,
                'addresses': [a.to_dict() for a in addresses]
            })
        
        elif request.method == 'POST':
            data = request.get_json()
            
            # If this is the first address for the user, make it default
            existing_addresses = UserAddress.query.filter_by(user_id=current_user.id).count()
            is_default = data.get('is_default', False) or existing_addresses == 0
            
            # If setting as default, remove default from other addresses
            if is_default:
                UserAddress.query.filter_by(user_id=current_user.id, is_default=True).update({'is_default': False})
            
            # Create new address
            address = UserAddress(
                user_id=current_user.id,  # Use authenticated user's ID
                label=data['label'],
                recipient_name=data['recipient_name'],
                phone=data['phone'],
                address=data['address'],
                city=data['city'],
                province=data['province'],
                postal_code=data['postal_code'],
                is_default=is_default
            )
            
            db.session.add(address)
            db.session.commit()
            
            return jsonify({
                'success': True,
                'address': address.to_dict()
            })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })

# Cart Management
@app.route('/api/cart', methods=['GET', 'POST', 'PUT', 'DELETE'])
def cart_management():
    """Manage shopping cart"""
    try:
        if request.method == 'GET':
            # Get actual cart items from database
            cart_items = Cart.query.filter_by(user_id=1).all()  # Demo user ID
            cart_data = []
            
            for item in cart_items:
                cart_data.append({
                    'id': item.id,
                    'product_id': item.product_id,
                    'product': item.product.to_dict() if item.product else None,
                    'quantity': item.quantity,
                    'selected_variations': json.loads(item.selected_variations) if item.selected_variations else {}
                })
            
            return jsonify({
                'success': True,
                'cart_items': cart_data,
                'total_items': len(cart_data)
            })
        
        elif request.method == 'POST':
            data = request.get_json()
            
            # Add item to cart
            product_id = int(data.get('product_id'))
            quantity = int(data.get('quantity', 1))
            product = Product.query.get_or_404(product_id)

            available = int(product.stock or 0)
            if available <= 0:
                return jsonify({'success': False, 'error': 'Produk stok habis'}), 400
            if quantity > available:
                return jsonify({'success': False, 'error': 'Jumlah melebihi stok tersedia'}), 400

            # Merge with existing cart item for same product if any
            existing = Cart.query.filter_by(user_id=1, product_id=product_id).first()
            if existing:
                new_qty = int(existing.quantity or 0) + quantity
                if new_qty > available:
                    return jsonify({'success': False, 'error': 'Jumlah keranjang melebihi stok tersedia'}), 400
                existing.quantity = new_qty
                existing.selected_variations = json.dumps(data.get('selected_variations', {}))
                db.session.commit()
                return jsonify({'success': True, 'message': 'Keranjang diperbarui', 'cart_item': existing.to_dict()})
            else:
                cart_item = Cart(
                    user_id=1,  # Demo user ID
                    product_id=product_id,
                    quantity=quantity,
                    selected_variations=json.dumps(data.get('selected_variations', {}))
                )
                db.session.add(cart_item)
                db.session.commit()
                return jsonify({
                    'success': True,
                    'message': 'Item added to cart',
                    'cart_item': cart_item.to_dict()
                })
        
        elif request.method == 'PUT':
            data = request.get_json()
            cart_item = Cart.query.get(data['cart_id'])
            
            if cart_item:
                # Validate against product stock
                new_qty = int(data.get('quantity', cart_item.quantity))
                product = Product.query.get(cart_item.product_id)
                available = int(product.stock or 0)
                if available <= 0:
                    return jsonify({'success': False, 'error': 'Produk stok habis'}), 400
                if new_qty < 1:
                    return jsonify({'success': False, 'error': 'Jumlah tidak valid'}), 400
                if new_qty > available:
                    return jsonify({'success': False, 'error': 'Jumlah melebihi stok tersedia'}), 400
                cart_item.quantity = new_qty
                cart_item.selected_variations = json.dumps(data.get('selected_variations', {}))
                db.session.commit()
                
                return jsonify({
                    'success': True,
                    'message': 'Cart updated'
                })
            
            return jsonify({
                'success': False,
                'error': 'Cart item not found'
            })
        
        elif request.method == 'DELETE':
            cart_item = Cart.query.get(request.args.get('cart_id'))
            
            if cart_item:
                db.session.delete(cart_item)
                db.session.commit()
                
                return jsonify({
                    'success': True,
                    'message': 'Item removed from cart'
                })
            
            return jsonify({
                'success': False,
                'error': 'Cart item not found'
            })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })

# Product Reviews
@app.route('/api/product/<int:product_id>/reviews', methods=['GET', 'POST'])
def product_reviews(product_id):
    """Get or create product reviews"""
    try:
        if request.method == 'GET':
            # Return real reviews from DB; compute average and count
            reviews = ProductReview.query.filter_by(product_id=product_id).order_by(ProductReview.created_at.desc()).all()
            count = len(reviews)
            avg = 0
            if count:
                total = sum(r.rating for r in reviews)
                avg = round(total / count, 2)
            return jsonify({
                'success': True,
                'reviews': [r.to_dict() for r in reviews],
                'average_rating': avg,
                'total_reviews': count
            })
        
        elif request.method == 'POST':
            data = request.get_json()
            
            # Create new review
            review = ProductReview(
                user_id=1,  # Demo user ID
                product_id=product_id,
                rating=data['rating'],
                review_text=data.get('review_text', '')
            )
            
            db.session.add(review)
            db.session.commit()
            
            return jsonify({
                'success': True,
                'message': 'Review submitted successfully',
                'review': review.to_dict()
            })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })

@app.route('/debug/reset-db')
def reset_database():
    if os.environ.get('ENABLE_DEBUG_ROUTES') != '1':
        return jsonify({'error': 'Not found'}), 404
    try:
        with app.app_context():
            # Only drop and recreate tables, preserve users
            db.drop_all()
            db.create_all()
            
            # Create admin user
            admin = User(username='admin', email='admin@example.com', role='admin')
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()
            
            return jsonify({'message': 'Database reset successfully'})
    except Exception as e:
        return jsonify({'error': str(e)})

@app.route('/debug/test-login')
def test_login():
    """Debug route to test login functionality"""
    if os.environ.get('ENABLE_DEBUG_ROUTES') != '1':
        return jsonify({'error': 'Not found'}), 404
    try:
        with app.app_context():
            # Check if admin user exists
            admin = User.query.filter_by(username='admin').first()
            if not admin:
                return jsonify({
                    'error': 'Admin user not found',
                    'users_count': User.query.count(),
                    'message': 'Run /debug/reset-db to create admin user'
                })
            
            # Test password check
            password_check = admin.check_password('admin123')
            
            return jsonify({
                'admin_exists': True,
                'admin_username': admin.username,
                'admin_email': admin.email,
                'admin_role': admin.role,
                'password_check': password_check,
                'users_count': User.query.count(),
                'message': 'Admin user found and password check result'
            })
    except Exception as e:
        return jsonify({
            'error': str(e),
            'message': 'Error testing login'
        }), 500

@app.route('/debug/create-admin')
def create_admin():
    """Debug route to create admin user"""
    if os.environ.get('ENABLE_DEBUG_ROUTES') != '1':
        return jsonify({'error': 'Not found'}), 404
    try:
        with app.app_context():
            # Check if admin already exists
            admin = User.query.filter_by(username='admin').first()
            if admin:
                return jsonify({
                    'message': 'Admin user already exists',
                    'username': admin.username,
                    'email': admin.email
                })
            
            # Create admin user
            admin = User(username='admin', email='admin@example.com', role='admin')
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()
            
            return jsonify({
                'message': 'Admin user created successfully',
                'username': 'admin',
                'password': 'admin123',
                'email': 'admin@example.com'
            })
    except Exception as e:
        return jsonify({
            'error': str(e),
            'message': 'Error creating admin user'
        }), 500

@app.route('/debug/create-sample-variations')
def create_sample_variations():
    """Create sample variations for existing products"""
    if os.environ.get('ENABLE_DEBUG_ROUTES') != '1':
        return jsonify({'error': 'Not found'}), 404
    try:
        with app.app_context():
            # Get existing products
            products = Product.query.all()
            
            if not products:
                return jsonify({'error': 'No products found. Create products first.'})
            
            # Create variations for each product
            variations_created = 0
            
            for product in products:
                # Skip if product already has variations
                if ProductVariation.query.filter_by(product_id=product.id).count() > 0:
                    continue
                
                # Create different variations based on product name
                if 'laptop' in product.name.lower() or 'gaming' in product.name.lower():
                    # Laptop variations
                    variations = [
                        {
                            'variation_name': 'SSD Storage',
                            'variation_options': ['256GB', '512GB', '1TB', '2TB'],
                            'is_required': True
                        },
                        {
                            'variation_name': 'RAM',
                            'variation_options': ['8GB', '16GB', '32GB'],
                            'is_required': True
                        }
                    ]
                elif 'jeans' in product.name.lower() or 'celana' in product.name.lower():
                    # Clothing variations
                    variations = [
                        {
                            'variation_name': 'Ukuran',
                            'variation_options': ['S', 'M', 'L', 'XL', 'XXL'],
                            'is_required': True
                        },
                        {
                            'variation_name': 'Warna',
                            'variation_options': ['Hitam', 'Biru', 'Abu-abu'],
                            'is_required': True
                        }
                    ]
                elif 'ipad' in product.name.lower():
                    # Tablet variations
                    variations = [
                        {
                            'variation_name': 'Storage',
                            'variation_options': ['64GB', '128GB', '256GB', '512GB'],
                            'is_required': True
                        },
                        {
                            'variation_name': 'Warna',
                            'variation_options': ['Space Gray', 'Silver', 'Gold'],
                            'is_required': True
                        }
                    ]
                elif 'skincare' in product.name.lower() or 'glow' in product.name.lower():
                    # Skincare variations
                    variations = [
                        {
                            'variation_name': 'Aroma',
                            'variation_options': ['Original', 'Mint', 'Tea Tree'],
                            'is_required': True
                        },
                        {
                            'variation_name': 'Ukuran',
                            'variation_options': ['100ml', '200ml', '300ml'],
                            'is_required': True
                        }
                    ]
                else:
                    # Default variations
                    variations = [
                        {
                            'variation_name': 'Varian',
                            'variation_options': ['Standard', 'Premium'],
                            'is_required': True
                        }
                    ]
                
                # Create variations for this product
                for variation_data in variations:
                    variation = ProductVariation(
                        product_id=product.id,
                        variation_name=variation_data['variation_name'],
                        variation_options=json.dumps(variation_data['variation_options']),
                        is_required=variation_data['is_required']
                    )
                    db.session.add(variation)
                    variations_created += 1
            
            db.session.commit()
            
            return jsonify({
                'message': f'Successfully created {variations_created} variations',
                'total_variations': ProductVariation.query.count()
            })
    except Exception as e:
        return jsonify({'error': str(e)})

@app.route('/debug/create-products')
def create_sample_products():
    if os.environ.get('ENABLE_DEBUG_ROUTES') != '1':
        return jsonify({'error': 'Not found'}), 404
    try:
        with app.app_context():
            # Get or create category
            category = Category.query.filter_by(name='Electronics').first()
            if not category:
                category = Category(name='Electronics', description='Electronic devices and accessories')
                db.session.add(category)
                db.session.commit()
            
            # Create sample products
            sample_products = [
                {
                    'name': 'ADVAN AI GEN Amd Ryzen 7 8845HS RAM16GB SSD2TB 14" Ips Windows 11',
                    'description': 'Laptop gaming dengan processor AMD Ryzen 7 terbaru',
                    'price': 8949000,
                    'stock': 25,
                    'image_url': 'https://via.placeholder.com/500x400',
                    'store_name': 'SKYTECH STORE ID',
                    'store_rating': 5.0,
                    'store_products': '1.2RB',
                    'store_joined': '2 Tahun',
                    'rating': 5.0,
                    'review_count': 101,
                    'sold_count': 100
                },
                {
                    'name': 'Gizmo - Celana Jeans Wide Leg Premium Denim',
                    'description': 'Celana jeans dengan model wide leg yang trendy',
                    'price': 179550,
                    'stock': 50,
                    'image_url': 'https://via.placeholder.com/500x400',
                    'store_name': 'Gizmoclothes',
                    'store_rating': 4.9,
                    'store_products': '500+',
                    'store_joined': '1 Tahun',
                    'rating': 4.9,
                    'review_count': 50,
                    'sold_count': 50
                },
                {
                    'name': 'Apple iPad 11th Gen 11-inch A15 Bionic Chip',
                    'description': 'iPad terbaru dengan chip A15 Bionic yang powerful',
                    'price': 5946000,
                    'stock': 15,
                    'image_url': 'https://via.placeholder.com/500x400',
                    'store_name': 'Studio Ponset Store',
                    'store_rating': 4.9,
                    'store_products': '800+',
                    'store_joined': '3 Tahun',
                    'rating': 4.9,
                    'review_count': 2,
                    'sold_count': 2
                },
                {
                    'name': 'ASUS ROG ASTRAL GeForce RTX 4090 Gaming Laptop',
                    'description': 'Laptop gaming dengan GPU RTX 4090 untuk performa maksimal',
                    'price': 56960000,
                    'stock': 5,
                    'image_url': 'https://via.placeholder.com/500x400',
                    'store_name': 'Iono Expert Computer',
                    'store_rating': 5.0,
                    'store_products': '300+',
                    'store_joined': '4 Tahun',
                    'rating': 5.0,
                    'review_count': 8,
                    'sold_count': 8
                },
                {
                    'name': 'MS GLOW FOR MEN All Variant Skincare Set',
                    'description': 'Paket lengkap skincare untuk pria dari MS Glow',
                    'price': 152000,
                    'stock': 100,
                    'image_url': 'https://via.placeholder.com/500x400',
                    'store_name': 'Ms Glow Hypo Jakarta',
                    'store_rating': 4.9,
                    'store_products': '2.5RB',
                    'store_joined': '5 Tahun',
                    'rating': 4.9,
                    'review_count': 8,
                    'sold_count': 8
                }
            ]
            
            created_count = 0
            for product_data in sample_products:
                existing_product = Product.query.filter_by(name=product_data['name']).first()
                if not existing_product:
                    new_product = Product(
                        name=product_data['name'],
                        description=product_data['description'],
                        price=product_data['price'],
                        stock=product_data['stock'],
                        category_id=category.id,
                        image_url=product_data['image_url'],
                        store_name=product_data['store_name'],
                        store_rating=product_data['store_rating'],
                        store_products=product_data['store_products'],
                        store_joined=product_data['store_joined'],
                        rating=product_data['rating'],
                        review_count=product_data['review_count'],
                        sold_count=product_data['sold_count']
                    )
                    db.session.add(new_product)
                    created_count += 1
            
            db.session.commit()
            return jsonify({
                'message': f'Successfully created {created_count} products',
                'total_products': Product.query.count()
            })
    except Exception as e:
        return jsonify({'error': str(e)})

@app.route('/product/<int:product_id>')
def product_detail(product_id):
    try:
        product = Product.query.get(product_id)
        if not product:
            return "Product not found", 404
        return render_template('users/product_detail.html', product=product)
    except Exception as e:
        print(f"Error in product_detail: {e}")
        return "Internal Server Error", 500

# User Profile Routes
@app.route('/profile')
def profile_page():
    return render_template('users/profile.html')

@app.route('/api/user/profile', methods=['GET'])
@token_required
def get_user_profile(current_user):
    """Get current user's profile information"""
    try:
        profile_data = current_user.to_dict()
        profile_data['transaction_count'] = current_user.get_transaction_count()
        return jsonify({
            'success': True,
            'profile': profile_data
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/user/profile', methods=['PUT'])
@token_required
def update_user_profile(current_user):
    """Update current user's profile information"""
    try:
        # Support multipart/form-data for profile photo upload
        if request.content_type and 'multipart/form-data' in request.content_type:
            form = request.form
            files = request.files
            
            # Update text fields
            if 'full_name' in form:
                current_user.full_name = form.get('full_name')
            if 'phone' in form:
                current_user.phone = form.get('phone')
            if 'address' in form:
                current_user.address = form.get('address')
            
            # Handle profile photo upload
            profile_photo = files.get('profile_photo')
            if profile_photo and profile_photo.filename and allowed_file(profile_photo.filename):
                filename = secure_filename(profile_photo.filename)
                unique_name = f"profile_{uuid.uuid4().hex}_{filename}"
                os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
                photo_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_name)
                profile_photo.save(photo_path)
                current_user.profile_photo = f"/static/uploads/{unique_name}"
        else:
            # Handle JSON data
            data = request.get_json() or {}
            
            if 'full_name' in data:
                current_user.full_name = data.get('full_name')
            if 'phone' in data:
                current_user.phone = data.get('phone')
            if 'address' in data:
                current_user.address = data.get('address')
            if 'profile_photo' in data:
                current_user.profile_photo = data.get('profile_photo')
        
        db.session.commit()
        
        profile_data = current_user.to_dict()
        profile_data['transaction_count'] = current_user.get_transaction_count()
        
        return jsonify({
            'success': True,
            'message': 'Profile updated successfully',
            'profile': profile_data
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/user/logout', methods=['POST'])
@token_required
def logout_user(current_user):
    """Logout user (client-side token removal)"""
    return jsonify({
        'success': True,
        'message': 'Logged out successfully'
    })

# Initialize database tables
def create_tables():
    with app.app_context():
        # Create tables without dropping existing data
        db.create_all()
        
        # Add new profile columns if they don't exist
        try:
            # Try to add the new columns
            with db.engine.connect() as conn:
                # Check if columns exist before adding
                result = conn.execute(db.text("SHOW COLUMNS FROM user LIKE 'full_name'"))
                if not result.fetchone():
                    conn.execute(db.text("ALTER TABLE user ADD COLUMN full_name VARCHAR(200)"))
                    conn.execute(db.text("ALTER TABLE user ADD COLUMN phone VARCHAR(20)"))
                    conn.execute(db.text("ALTER TABLE user ADD COLUMN address TEXT"))
                    conn.execute(db.text("ALTER TABLE user ADD COLUMN profile_photo VARCHAR(500)"))
                    conn.commit()
                    print("Profile columns added to user table")
        except Exception as e:
            print(f"Profile columns may already exist: {e}")
        
        # Create admin user if not exists
        try:
            admin = User.query.filter_by(username='admin').first()
            if not admin:
                admin = User(username='admin', email='admin@example.com', role='admin')
                admin.set_password('admin123')
                db.session.add(admin)
                db.session.commit()
                print("Admin user created: username=admin, password=admin123")
            else:
                print("Admin user already exists")
        except Exception as e:
            print(f"Error with admin user: {e}")
        
        print("Database initialized successfully!")

if __name__ == '__main__':
    create_tables()
    app.run(debug=True)
