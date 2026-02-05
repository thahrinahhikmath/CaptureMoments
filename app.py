from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import boto3
import uuid
import logging
from botocore.exceptions import ClientError

app = Flask(__name__)
app.secret_key = 'capture_moments_secret'

# AWS DynamoDB Setup
dynamodb = boto3.resource('dynamodb', region_name='ap-south-1')
users_table = dynamodb.Table('photography_users')
bookings_table = dynamodb.Table('photography_bookings')

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@app.route('/')
def index():
    if 'username' in session:
        return redirect(url_for('home'))
    return render_template('index.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if 'username' in session:
        return redirect(url_for('home'))
    if request.method == 'POST':
        fullname = request.form['fullname']
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        try:
            response = users_table.get_item(Key={'username': username})
            if 'Item' in response:
                flash('Username already exists!', 'error')
                return redirect(url_for('signup'))
            users_table.put_item(Item={
                'username': username,
                'password': generate_password_hash(password),
                'fullname': fullname,
                'email': email,
                'created_at': datetime.now().isoformat()
            })
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
        except ClientError as e:
            logger.error(f"Database error during signup: {e}")
            flash('An error occurred during registration.', 'error')
    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'username' in session:
        return redirect(url_for('home'))
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        try:
            response = users_table.get_item(Key={'username': username})
            user = response.get('Item')
            if user and check_password_hash(user['password'], password):
                session['username'] = username
                session['fullname'] = user['fullname']
                flash('Login successful!', 'success')
                return redirect(url_for('home'))
            else:
                flash('Invalid username or password', 'error')
        except ClientError as e:
            logger.error(f"Database error during login: {e}")
            flash('An error occurred during login.', 'error')
    return render_template('login.html')

@app.route('/home')
def home():
    if 'username' not in session:
        return redirect(url_for('login'))
    return render_template('home.html', fullname=session['fullname'])

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/services')
def services():
    return render_template('services.html')

@app.route('/photographers')
def photographers():
    return render_template('photographers.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')

@app.route('/booking', methods=['GET', 'POST'])
def booking():
    if 'username' not in session:
        flash('Please login to book a photographer', 'error')
        return redirect(url_for('login'))
    if request.method == 'POST':
        try:
            booking_id = str(uuid.uuid4())
            booking_data = {
                'booking_id': booking_id,
                'username': session['username'],
                'name': request.form['name'],
                'email': request.form['email'],
                'event_type': request.form['event_type'],
                'photographer': request.form['photographer'],
                'start_date': request.form['start_date'],
                'booking_date': datetime.now().isoformat(),
                'status': 'Confirmed'
            }
            bookings_table.put_item(Item=booking_data)
            logger.info(f"Booking created with ID: {booking_id}")
            return redirect(url_for('success'))
        except Exception as e:
            logger.error(f"Error in booking form: {e}")
            flash('An error occurred. Please try again.', 'error')
    return render_template('booking.html')

@app.route('/success')
def success():
    if 'username' not in session:
        return redirect(url_for('login'))
    return render_template('success.html')

@app.route('/logout')
def logout():
    session.pop('username', None)
    session.pop('fullname', None)
    flash('You have been logged out', 'info')
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)