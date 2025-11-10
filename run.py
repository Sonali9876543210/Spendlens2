import sqlite3
import json
from flask import Flask, render_template_string, request, jsonify, g, Response

# --- Configuration ---
app = Flask(__name__)
app.config['SECRET_KEY'] = 'a_very_secret_key_for_spendlens'
DATABASE = 'spendlens.db'

# --- SQLite Setup ---
def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def init_db():
    with app.app_context():
        db = get_db()
        # Ensure schema.sql is in the same directory as run.py
        with open('schema.sql', mode='r') as f:
            db.cursor().executescript(f.read())
        db.commit()

# --- HTML Template (Combined index.html) ---
INDEX_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>Spendlens</title>
  <link rel="preconnect" href="https://fonts.googleapis.com"/>
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin/>
  <link href="https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&display=swap" rel="stylesheet"/>
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css"/>
  <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
  
  <link rel="stylesheet" href="/style.css">
  <link rel="manifest" href="/manifest.json"> 
  <meta name="theme-color" content="#4CAF50">
  <link rel="icon" href="/logo.png" type="image/png">

</head>

<script>
  if ('serviceWorker' in navigator) {
    // Service worker file moved to a direct route
    navigator.serviceWorker.register('/service-worker.js');
  }
</script>


<body class="layout">
  
  <div class="background-animation">
    <span></span><span></span><span></span><span></span><span></span>
    <span></span><span></span><span></span><span></span><span></span>
  </div>

  <aside class="sidebar" id="sidebar" aria-hidden="false">
    <div class="sidebar-header">
      <button id="collapse-toggle" class="collapse-toggle" aria-label="Collapse sidebar"><i class="fa-solid fa-angles-left"></i></button>
      <span class="brand"><i class="fa-solid fa-chart-pie"></i><b>Spendlens</b></span>
      <button id="sidebar-close" class="sidebar-close" aria-label="Close navigation"><i class="fa-solid fa-xmark"></i></button>
    </div>
    <nav class="sidebar-nav">
      <ul>
        <li><a data-view="home" class="active"><i class="fas fa-house"></i><span class="label">Home</span></a></li>
        <li><a data-view="dashboard"><i class="fas fa-tachometer-alt"></i><span class="label">Dashboard</span></a></li>
        <li><a data-view="add-expense"><i class="fas fa-plus"></i><span class="label">Add Expense</span></a></li>
        <li><a data-view="all-expenses"><i class="fas fa-wallet"></i><span class="label">All Expenses</span></a></li>
        <li><a data-view="bill-photos"><i class="fas fa-camera-retro"></i><span class="label">Bill Photos</span></a></li>
      </ul>
    </nav>
    <div class="sidebar-footer">
      <div class="avatar" id="sidebar-avatar-initial">U</div>
      <div class="user-info"><h4>Hi, <span id="user-name-display">User</span></h4><p>Personal Finance</p></div>
      <button id="rename-btn" class="rename-btn-style" aria-label="Rename User"><i class="fa-solid fa-pen-to-square"></i></button>
    </div>
  </aside>

  <div class="overlay" id="overlay"></div>

  <main class="main-content">
    <div class="topbar">
      <button class="menu-toggle-btn" id="menu-toggle" aria-label="Open menu"><i class="fas fa-bars"></i></button>
      <div class="right-actions" id="right-actions-container">
        <div class="filter-controls" id="filter-controls-group">
          <button class="filter-btn active" data-filter="all">All</button>
          <button class="filter-btn" data-filter="personal"><i class="fas fa-user"></i> Personal</button>
          <button class="filter-btn" data-filter="organization"><i class="fas fa-building"></i> Organization</button>
        </div>
        <div class="topbar-actions-group">
          <button id="set-income-btn" class="ghost-btn"><i class="fas fa-chart-line"></i> Set Income</button>
          <button id="set-budget-btn" class="ghost-btn"><i class="fas fa-bullseye"></i> Set Budget</button>
          <button id="header-add-btn" class="add-btn"><i class="fas fa-plus"></i> Add Expense</button>
        </div>
      </div>
    </div>

    <header class="header">
      <div class="header-title">
        <h1 id="dashboard-title">Home</h1>
        <p id="dashboard-subtitle">Welcome to Spendlens</p>
      </div>
    </header>

    <div id="home-view" class="view active">
      
      <section id="home-hero-empty" class="home-hero fade-in-up">
        <div class="hero-icon"><i class="fa-solid fa-chart-pie"></i></div>
        <h2>Welcome to <span>Spendlens</span></h2>
        <p class="lead">Take control of your finances. Spendlens helps you understand, track, and improve your spending habits in a simple, visual way.</p>
        <button id="home-cta-add-first" class="btn primary btn-lg"><i class="fas fa-plus"></i> Add Your First Expense</button>
      </section>

      <section id="home-hero-active" class="home-hero fade-in-up hidden">
        <h2>Welcome back to <span>Spendlens</span></h2>
        <p class="lead">Your financial overview is ready. Continue tracking to reach your goals.</p>
        <div class="hero-actions">
            <button id="home-cta-manage" class="btn primary btn-lg"><i class="fas fa-tachometer-alt"></i> Manage Expenses</button>
            <button id="home-cta-add" class="btn secondary btn-lg"><i class="fas fa-plus"></i> Add Expense</button>
        </div>
      </section>

      <div id="home-summary-section" class="cards-container home-summary hidden">
        <div class="stat-card card-pop" style="--delay:.05s">
          <div class="icon income"><i class="fas fa-hand-holding-usd"></i></div>
          <div class="info"><p>THIS MONTH'S INCOME</p><h3 id="home-this-month-income">₹0.00</h3><p id="home-income-remark">Tap "Set Income" to start</p></div>
        </div>
        <div class="stat-card card-pop" style="--delay:.15s">
          <div class="icon dollar"><i class="fas fa-rupee-sign"></i></div>
          <div class="info"><p>SPENT SO FAR</p><h3 id="home-this-month">₹0.00</h3><p>Of your income</p></div>
        </div>
        <div class="stat-card card-pop" style="--delay:.25s">
          <div class="icon calendar"><i class="fas fa-calendar-day"></i></div>
          <div class="info"><p>DAILY AVG</p><h3 id="home-daily-avg">₹0.00</h3><p>For current month</p></div>
        </div>
        <div class="stat-card card-pop" style="--delay:.35s">
          <div class="icon spent"><i class="fas fa-bullseye"></i></div>
          <div class="info"><p>REMAINING BALANCE</p><h3 id="home-balance">—</h3><p id="home-budget-remark">After all expenses</p></div>
        </div>
      </div>

      <section class="home-guide-box fade-in-up" style="--delay: .4s">
          <div class="guide-icon"><i class="fa-solid fa-circle-info"></i></div>
          <div class="guide-content">
              <h3>How to use Spendlens</h3>
              <p>Use <b>Add Expense</b> to record your daily purchases. Set a <b>Monthly Budget</b> to get alerts if you overspend. Track your <b>Mood</b> with every transaction to understand your emotional spending triggers.</p>
          </div>
      </section>

      <section id="home-features-section" class="home-features-grid">
        <div class="feature-card card-pop" style="--delay:.5s">
          <i class="fa-solid fa-chart-line"></i>
          <h3>Visualize Trends</h3>
          <p>See where your money goes with dashboard charts for categories and spending over time.</p>
        </div>
        <div class="feature-card card-pop" style="--delay:.6s">
          <i class="fa-solid fa-bullseye"></i>
          <h3>Set Budgets</h3>
          <p>Define your monthly budget and keep your financial goals on track.</p>
        </div>
        <div class="feature-card card-pop" style="--delay:.7s">
          <i class="fa-solid fa-face-smile"></i>
          <h3>Track Moods</h3>
          <p>Reflect on your purchases by adding a mood to each expense for mindful spending.</p>
        </div>
      </section>

    </div>

    <div id="dashboard-view" class="view">
      <div id="budget-banner" class="budget-banner hidden"><i class="fa-solid fa-triangle-exclamation"></i><span id="budget-banner-text">You have crossed your monthly budget.</span></div>
      <div class="cards-container">
        <div class="stat-card"><div class="icon income"><i class="fas fa-hand-holding-usd"></i></div><div class="info"><p>MONTHLY INCOME</p><h3 id="monthly-income">₹0.00</h3><p>Total received</p></div></div>
        <div class="stat-card"><div class="icon dollar"><i class="fas fa-rupee-sign"></i></div><div class="info"><p>THIS MONTH SPENT</p><h3 id="this-month-spent">₹0.00</h3><p>Expenses so far</p></div></div>
        <div class="stat-card"><div class="icon calendar"><i class="fas fa-calendar-day"></i></div><div class="info"><p>DAILY AVERAGE</p><h3 id="daily-average">₹0.00</h3><p>Current month</p></div></div>
        <div class="stat-card"><div class="icon transactions"><i class="fas fa-wallet"></i></div><div class="info"><p>REMAINING BALANCE</p><h3 id="remaining-balance">₹0.00</h3><p>Income - Expenses</p></div></div>
      </div>
      <div class="charts-container">
        <div class="card chart-card"><h3>Spending Trend</h3><canvas id="spending-trend-chart"></canvas></div>
        <div class="card chart-card"><h3>The Categories</h3><canvas id="categories-chart"></canvas></div>
      </div>
      <div class="lists-container">
        <div class="card recent-expenses"><h3>Recent Expenses</h3><ul id="recent-expenses-list"></ul></div>
        <div class="card upcoming-payments">
          <div class="upcoming-payments-header">
              <h3>Upcoming Payments</h3>
              <button id="add-payment-btn" class="btn primary" style="padding: 0.5rem 1rem;"><i class="fas fa-plus"></i> Add Payment</button>
          </div>
          <ul id="upcoming-payments-list">
            </ul>
        </div>
        </div>
    </div>

    <div id="add-expense-view" class="view">
      <div class="card">
        <h2>Add New Expense</h2>
        <p>Record your spending quickly and easily</p>
        <form id="add-expense-form">
          <div class="form-group">
            <label>Expense Type *</label>
            <div class="expense-type-selector">
              <div class="type-box selected" data-type="personal"><i class="fas fa-user"></i><span>Personal</span></div>
              <div class="type-box" data-type="organization"><i class="fas fa-building"></i><span>Organization</span></div>
            </div>
            <input type="hidden" id="expense-type" value="personal">
          </div>
          <div class="form-section">
            <div class="form-group"><label for="expense-amount">Amount *</label><input type="number" id="expense-amount" placeholder="₹ 0.00" required step="0.01"></div>
            <div class="form-group"><label for="expense-category">Category *</label><select id="expense-category" required>
              <option>Food & Dining</option><option>Travel</option><option>Education</option><option>Entertainment</option><option>Shopping</option><option>Other</option>
            </select></div>
          </div>
          <div class="form-group"><label for="expense-desc">Description *</label><input type="text" id="expense-desc" placeholder="What did you spend on?" required></div>
          <div class="form-section">
            <div class="form-group"><label for="expense-date">Date *</label><input type="date" id="expense-date" required></div>
            <div class="form-group"><label for="payment-method">Payment Method</label><select id="payment-method"><option>Credit Card</option><option>Debit Card</option><option>Cash</option><option>UPI</option><option>Bank Transfer</option></select></div>
          </div>
          <div class="form-group"><label for="mood">How did this purchase make you feel? (Mood)</label><select id="mood"><option value="">Select mood (optional)</option><option value="😊 Happy">😊 Happy</option><option value="😌 Satisfied">😌 Satisfied</option><option value="😐 Neutral">😐 Neutral</option><option value="😕 Unsure">😕 Unsure</option><option value="😞 Regret">😞 Regret</option></select></div>
          <div class="form-group"><label for="location">Location (Optional)</label><input type="text" id="location" placeholder="Where did you make this purchase?"></div>
          
          <div class="form-group">
              <label for="bill-photo-upload">Bill/Receipt Photo (Optional)</label>
              <input type="file" id="bill-photo-upload" accept="image/*" />
          </div>

          <div class="form-actions"><button type="button" class="cancel-btn">Cancel</button><button type="submit" class="save-btn">Save Expense</button></div>
        </form>
      </div>
    </div>

    <div id="all-expenses-view" class="view">
      <div class="card">
        <h2>All Expenses</h2>
        <div class="table-container">
          <table class="expenses-table">
            <thead>
              <tr>
                <th data-label="Date">Date</th>
                <th data-label="Description">Description</th>
                <th data-label="Category">Category</th>
                <th data-label="Amount">Amount</th>
                <th data-label="Payment Method">Payment Method</th>
                <th data-label="Type">Type</th>
                <th data-label="Location">Location</th>
                <th data-label="Mood">Mood</th>
                <th data-label="Image">Image</th>
                <th data-label="Action">Action</th>
              </tr>
            </thead>
            <tbody id="all-expenses-tbody"></tbody>
          </table>
        </div>
      </div>
    </div>
    
    <div id="bill-photos-view" class="view">
        <div class="card">
            <h2>Bill & Receipt Photos</h2>
            <p>Photos added from the 'Add Expense' view appear here. Click on an image to view it larger.</p>

            <div class="bill-gallery" id="bill-gallery">
                </div>
            
            <p style="margin-top: 1rem; font-size: 0.9em; color: gray;">
                Note: Data is saved to a SQLite database on the server, but all data is lost if the server is reset or if the user is not authenticated.
            </p>
        </div>
    </div>
  </main>

  <nav class="mobile-bottom-nav">
    <a data-view="home" class="mobile-nav-link active">
      <i class="fas fa-house"></i>
      <span>Home</span>
    </a>
    <a data-view="dashboard" class="mobile-nav-link">
      <i class="fas fa-tachometer-alt"></i>
      <span>Dashboard</span>
    </a>
    <a data-view="add-expense" class="mobile-nav-link add-expense-fab">
      <i class="fas fa-plus"></i>
    </a>
    <a data-view="all-expenses" class="mobile-nav-link">
      <i class="fas fa-wallet"></i>
      <span>Expenses</span>
    </a>
    <a data-view="bill-photos" class="mobile-nav-link">
      <i class="fas fa-camera-retro"></i>
      <span>Photos</span>
    </a>
  </nav>
    
  <div id="welcome-modal" class="modal" aria-hidden="true" role="dialog" aria-modal="true" aria-labelledby="welcome-modal-title">
    <div class="modal-dialog">
      <div class="modal-header">
        <h3 id="welcome-modal-title"><i class="fa-solid fa-hand-wave"></i> Welcome to Spendlens</h3>
        <p class="modal-subtitle">What should we call you? (Data is saved on the server)</p>
      </div>
      <form id="welcome-form" class="modal-body">
        <div class="form-group">
          <label for="user-name-input">Your Name *</label>
          <input type="text" id="user-name-input" placeholder="Enter your name" required maxlength="20" />
        </div>
        <div class="modal-actions">
          <button type="submit" class="btn primary" id="welcome-save-btn">Get Started</button>
        </div>
      </form>
    </div>
  </div>

  <div id="budget-modal" class="modal" aria-hidden="true" role="dialog" aria-modal="true" aria-labelledby="budget-modal-title">
    <div class="modal-dialog">
      <button class="modal-close" id="budget-modal-close" aria-label="Close budget modal"><i class="fa-solid fa-xmark"></i></button>
      <div class="modal-header"><h3 id="budget-modal-title"><i class="fa-solid fa-bullseye"></i> Set Monthly Budget</h3><p class="modal-subtitle">Choose an amount to cap your spending for the current month.</p></div>
      <form id="budget-form" class="modal-body">
        <div class="form-group"><label for="budget-month">Month</label><input type="text" id="budget-month" readonly /></div>
        <div class="form-group"><label for="budget-amount">Budget Amount (₹) *</label><input type="number" id="budget-amount" placeholder="₹ 0.00" step="0.01" min="0" required /></div>
        <div class="modal-actions"><button type="button" class="btn secondary" id="budget-cancel">Cancel</button><button type="submit" class="btn primary">Save Budget</button></div>
      </form>
    </div>
  </div>

  <div id="income-modal" class="modal" aria-hidden="true" role="dialog" aria-modal="true" aria-labelledby="income-modal-title">
    <div class="modal-dialog">
      <button class="modal-close" id="income-modal-close" aria-label="Close income modal"><i class="fa-solid fa-xmark"></i></button>
      <div class="modal-header"><h3 id="income-modal-title"><i class="fas fa-hand-holding-usd"></i> Set Monthly Income</h3><p class="modal-subtitle">Set your total expected income for the current month.</p></div>
      <form id="income-form" class="modal-body">
        <div class="form-group"><label for="income-month">Month</label><input type="text" id="income-month" readonly /></div>
        <div class="form-group"><label for="income-amount">Income Amount (₹) *</label><input type="number" id="income-amount" placeholder="₹ 0.00" step="0.01" min="0" required /></div>
        <div class="modal-actions"><button type="button" class="btn secondary" id="income-cancel">Cancel</button><button type="submit" class="btn primary">Save Income</button></div>
      </form>
    </div>
  </div>
  
  <div id="add-payment-modal" class="modal" aria-hidden="true" role="dialog" aria-modal="true" aria-labelledby="add-payment-modal-title">
    <div class="modal-dialog">
      <button class="modal-close" id="add-payment-modal-close" aria-label="Close payment modal"><i class="fa-solid fa-xmark"></i></button>
      <div class="modal-header"><h3 id="add-payment-modal-title"><i class="fas fa-calendar-alt"></i> Add Upcoming Payment</h3><p class="modal-subtitle">Schedule a future payment or bill.</p></div>
      <form id="add-payment-form" class="modal-body">
        <div class="form-group"><label for="payment-desc">Description *</label><input type="text" id="payment-desc" placeholder="e.g. Electricity Bill, Rent" required /></div>
        <div class="form-group"><label for="payment-amount">Amount (₹) *</label><input type="number" id="payment-amount" placeholder="₹ 0.00" step="0.01" min="0" required /></div>
        <div class="form-group"><label for="payment-date">Due Date *</label><input type="date" id="payment-date" required /></div>
        
        <div class="form-group">
            <input type="checkbox" id="payment-repeat" style="width: auto; margin-right: 0.5rem;"/>
            <label for="payment-repeat" style="display: inline;">Repeat this payment?</label>
        </div>
        <div class="form-group hidden" id="repeat-after-group">
            <label for="payment-repeat-days">Repeat After (Days) *</label>
            <input type="number" id="payment-repeat-days" placeholder="e.g. 30 for monthly" min="1" disabled />
        </div>

        <div class="modal-actions"><button type="button" class="btn secondary" id="payment-cancel">Cancel</button><button type="submit" class="btn primary">Schedule Payment</button></div>
      </form>
    </div>
  </div>
  <div id="delete-modal" class="modal" aria-hidden="true" role="dialog" aria-modal="true" aria-labelledby="delete-modal-title">
    <div class="modal-dialog">
      <button class="modal-close" id="delete-modal-close" aria-label="Close delete modal"><i class="fa-solid fa-xmark"></i></button>
      <div class="modal-header"><h3 id="delete-modal-title"><i class="fa-solid fa-trash-can"></i> Confirm Deletion</h3><p class="modal-subtitle">Are you sure you want to delete the selected expense?</p></div>
      <div class="modal-body">
        <p>This action **cannot be undone**.</p>
        <p>Expense to be deleted: <b id="expense-to-delete-info"></b></p>
      </div>
      <div class="modal-actions">
        <button type="button" class="btn secondary" id="delete-cancel">Cancel</button>
        <button type="button" class="btn danger" id="delete-confirm"><i class="fa-solid fa-trash-can"></i> Delete Permanently</button>
      </div>
    </div>
  </div>

    <div id="delete-payment-modal" class="modal" aria-hidden="true" role="dialog" aria-modal="true" aria-labelledby="delete-payment-modal-title">
    <div class="modal-dialog">
      <button class="modal-close" id="delete-payment-modal-close" aria-label="Close delete payment modal"><i class="fa-solid fa-xmark"></i></button>
      <div class="modal-header"><h3 id="delete-payment-modal-title"><i class="fa-solid fa-trash-can"></i> Confirm Payment Deletion</h3><p class="modal-subtitle">Are you sure you want to delete this upcoming payment?</p></div>
      <div class="modal-body">
        <p>This action **cannot be undone**.</p>
        <p>Payment to be deleted: <b id="payment-to-delete-info"></b></p>
      </div>
      <div class="modal-actions">
        <button type="button" class="btn secondary" id="delete-payment-cancel">Cancel</button>
        <button type="button" class="btn danger" id="delete-payment-confirm"><i class="fa-solid fa-trash-can"></i> Delete Permanently</button>
      </div>
    </div>
  </div>

  <div id="photo-modal" class="modal" aria-hidden="true" role="dialog" aria-modal="true" aria-labelledby="photo-modal-title">
    <div class="modal-dialog">
      <button class="modal-close" id="photo-modal-close" aria-label="Close photo modal"><i class="fa-solid fa-xmark"></i></button>
      <img id="photo-modal-image" src="" alt="Bill Photo" />
    </div>
  </div>
  
  <div id="edit-expense-modal" class="modal" aria-hidden="true" role="dialog" aria-modal="true" aria-labelledby="edit-expense-modal-title">
    <div class="modal-dialog">
      <button class="modal-close" id="edit-expense-modal-close" aria-label="Close edit modal"><i class="fa-solid fa-xmark"></i></button>
      <div class="modal-header"><h3 id="edit-expense-modal-title"><i class="fas fa-pen-to-square"></i> Edit Expense</h3><p class="modal-subtitle">Update your transaction details.</p></div>
      
      <form id="edit-expense-form" class="modal-body">
        <input type="hidden" id="edit-expense-id" />
        
        <div class="form-group">
            <label>Expense Type *</label>
            <div class="expense-type-selector" id="edit-expense-type-selector">
              <div class="type-box" data-type="personal"><i class="fas fa-user"></i><span>Personal</span></div>
              <div class="type-box" data-type="organization"><i class="fas fa-building"></i><span>Organization</span></div>
            </div>
            <input type="hidden" id="edit-expense-type" value="personal">
          </div>
          
          <div class="form-section">
            <div class="form-group"><label for="edit-expense-amount">Amount *</label><input type="number" id="edit-expense-amount" placeholder="₹ 0.00" required step="0.01"></div>
            <div class="form-group"><label for="edit-expense-category">Category *</label><select id="edit-expense-category" required>
              <option>Food & Dining</option><option>Travel</option><option>Education</option><option>Entertainment</option><option>Shopping</option><option>Other</option>
            </select></div>
          </div>
          
          <div class="form-group"><label for="edit-expense-desc">Description *</label><input type="text" id="edit-expense-desc" placeholder="What did you spend on?" required></div>
          
          <div class="form-section">
            <div class="form-group"><label for="edit-expense-date">Date *</label><input type="date" id="edit-expense-date" required></div>
            <div class="form-group"><label for="edit-payment-method">Payment Method</label><select id="edit-payment-method"><option>Credit Card</option><option>Debit Card</option><option>Cash</option><option>UPI</option><option>Bank Transfer</option></select></div>
          </div>
          
          <div class="form-group"><label for="edit-mood">How did this purchase make you feel? (Mood)</label><select id="edit-mood"><option value="">Select mood (optional)</option><option value="😊 Happy">😊 Happy</option><option value="😌 Satisfied">😌 Satisfied</option><option value="😐 Neutral">😐 Neutral</option><option value="😕 Unsure">😕 Unsure</option><option value="😞 Regret">😞 Regret</option></select></div>
          
          <div class="form-group"><label for="edit-location">Location (Optional)</label><input type="text" id="edit-location" placeholder="Where did you make this purchase?"></div>

          <div class="form-group">
              <label>Bill/Receipt Photo</label>
              <div id="edit-photo-manager">
                  <div id="edit-photo-preview-container" class="hidden">
                      <img id="edit-bill-photo-preview" src="" alt="Bill Preview" />
                      <div class="photo-actions">
                          <button type="button" id="edit-view-photo-btn" class="btn secondary"><i class="fas fa-eye"></i> View</button>
                          <button type="button" id="edit-delete-photo-btn" class="btn danger"><i class="fas fa-trash"></i> Delete Photo</button>
                      </div>
                  </div>
                  
                  <div id="edit-photo-upload-container" class="hidden">
                      <input type="file" id="edit-bill-photo-upload" accept="image/*" />
                      <p class="form-note">Upload a new photo for this expense.</p>
                  </div>
              </div>
          </div>

        <div class="modal-actions">
            <button type="button" class="btn secondary" id="edit-expense-cancel">Cancel</button>
            <button type="submit" class="btn primary">Save Changes</button>
        </div>
      </form>
    </div>
  </div>

  <script src="/script.js"></script>
</body>
</html>
"""

# --- CSS Content (Combined style.css) ---
CSS_CONTENT = """
:root{ --brand:#18BC9C; --ink:#2C3E50; --sidebar-width:260px; --sidebar-width-collapsed:72px; }
*{box-sizing:border-box}

body.layout{ 
    font-family:'Poppins',sans-serif; 
    margin:0; 
    color:dimgray; 
    display:flex; 
    min-height:100dvh;
    position: relative; 
    z-index: 1;
}

.background-animation {
    position: fixed;
    top: 0;
    left: 0;
    width: 100%;
    height: 100vh;
    z-index: -1;
    overflow: hidden;
    background: linear-gradient(-45deg, #f0f2f5, #e8f8f5, #f9fbfd, #edf1f4);
    background-size: 400% 400%;
    animation: gradientBG 20s ease infinite;
}
@keyframes gradientBG {
    0% { background-position: 0% 50%; }
    50% { background-position: 100% 50%; }
    100% { background-position: 0% 50%; }
}
.background-animation span {
    position: absolute;
    display: block;
    width: 20px;
    height: 20px;
    bottom: -150px;
    background-color: rgba(255, 255, 255, 0.5);
    border-radius: 50%;
    animation: float 25s infinite;
    opacity: 0;
}
.background-animation span:nth-child(1) { left: 25%; width: 80px; height: 80px; animation-delay: 0s; animation-duration: 18s; }
.background-animation span:nth-child(2) { left: 10%; width: 20px; height: 20px; animation-delay: 2s; animation-duration: 12s; }
.background-animation span:nth-child(3) { left: 70%; width: 20px; height: 20px; animation-delay: 4s; }
.background-animation span:nth-child(4) { left: 40%; width: 60px; height: 60px; animation-delay: 0s; animation-duration: 18s; }
.background-animation span:nth-child(5) { left: 65%; width: 20px; height: 20px; animation-delay: 0s; }
.background-animation span:nth-child(6) { left: 75%; width: 110px; height: 110px; animation-delay: 3s; background-color: rgba(24, 188, 156, 0.1); }
.background-animation span:nth-child(7) { left: 35%; width: 150px; height: 150px; animation-delay: 7s; background-color: rgba(24, 188, 156, 0.1); }
.background-animation span:nth-child(8) { left: 50%; width: 25px; height: 25px; animation-delay: 15s; animation-duration: 45s; }
.background-animation span:nth-child(9) { left: 20%; width: 15px; height: 15px; animation-delay: 2s; animation-duration: 35s; }
.background-animation span:nth-child(10) { left: 85%; width: 150px; height: 150px; animation-delay: 0s; animation-duration: 22s; background-color: rgba(24, 188, 156, 0.1); }
@keyframes float { 0% { transform: translateY(0) rotate(0deg); opacity: 0; } 20% { opacity: 1; } 100% { transform: translateY(-1000px) rotate(720deg); opacity: 0; } }

.sidebar{ width:var(--sidebar-width); background:linear-gradient(180deg,#18BC9C 0%,#2C3E50 100%); color:#fff; display:flex; flex-direction:column; padding:1rem .9rem 1.25rem; position:sticky; top:0; height:100dvh; z-index:10; transition:width .25s ease; }
.sidebar.collapsed{ width:var(--sidebar-width-collapsed); }
.sidebar-header .brand{ display:inline-flex; align-items:center; gap:.5rem; font-weight:700; font-size:1.1rem; }
.sidebar.collapsed .sidebar-header .brand { display: none; }
.collapse-toggle{ border:none; background:rgba(255,255,255,.12); color:#fff; width:36px; height:36px; border-radius:10px; cursor:pointer; display:inline-grid; place-items:center; }    .sidebar-close{ display:none; }
.sidebar-nav ul{ list-style:none; padding:0; margin:0; flex-grow:1; }
.sidebar-nav li a{ display:flex; align-items:center; gap:.9rem; color:rgba(255,255,255,.95); text-decoration:none; padding:.75rem .8rem; border-radius:12px; margin-bottom:.35rem; transition:.2s; cursor:pointer; }
.sidebar-nav li a:hover,.sidebar-nav li a.active{ background:rgba(255,255,255,.12); color:#fff; }
.sidebar.collapsed .sidebar-nav .label{ display:none; }
.sidebar-footer{ margin-top:auto; display:flex; align-items:center; gap:.75rem; background:rgba(0,0,0,.2); padding:.8rem; border-radius:12px; }    .sidebar-footer .avatar{ width:40px; height:40px; border-radius:50%; background:#18BC9C; display:grid; place-items:center; min-width:40px; font-weight:600; font-size:1.1rem; padding-bottom:2px; }
.sidebar.collapsed .sidebar-footer .user-info{ display:none; }
.sidebar.collapsed .sidebar-footer { background: none; padding: 1.25rem 0; border-radius: 0; justify-content: center; }
.sidebar.collapsed .sidebar-footer .rename-btn-style { display: none; }
.sidebar-footer .rename-btn-style { background: transparent; border: none; color: rgba(255, 255, 255, 0.9); cursor: pointer; font-size: 1.1rem; padding: 0; margin-left: auto; transition: color 0.2s; }
.sidebar-footer .rename-btn-style:hover { color: #fff; }

.main-content{ flex:1; padding:1.25rem 2rem 2rem; position:relative; background: transparent; }
.topbar{ display:flex; align-items:center; justify-content:space-between; gap:1rem; margin-top:.75rem; }
.menu-toggle-btn{ background:transparent; border:none; font-size:1.4rem; cursor:pointer; color:#2C3E50; padding:.25rem; display:none; }
.right-actions{ display:flex; align-items:center; gap:.75rem; margin-left:auto; flex-wrap:wrap; }
.filter-controls{ display:flex; background:rgba(255,255,255,0.6); backdrop-filter: blur(5px); border: 1px solid rgba(255,255,255,0.8); border-radius:12px; padding:.3rem; }
.filter-btn{ background:transparent; border:none; padding:.5rem 1rem; border-radius:8px; cursor:pointer; color:slategray; font-weight:500; transition:.2s; display:flex; align-items:center; gap:.5rem; }
.filter-btn.active{ background:#fff; color:#000; box-shadow:0 2px 10px rgba(0,0,0,.1); }
.ghost-btn{ background:rgba(255,255,255,0.5); backdrop-filter: blur(5px); border:1px dashed var(--brand); color:var(--brand); padding:.55rem 1rem; border-radius:8px; cursor:pointer; font-weight:500; }
.add-btn{ background:var(--brand); color:#fff; padding:.7rem 1.2rem; border:none; border-radius:8px; cursor:pointer; font-weight:500; display:inline-flex; align-items:center; gap:.5rem; transition:.25s; }
.add-btn:hover{ transform:translateY(-1px); box-shadow:0 10px 20px rgba(24,188,156,.3); }
.header{ display:block; margin-top:.75rem; margin-bottom:1.25rem; }
.header-title h1{ margin:0; font-size:1.8rem; color:#000; }
.header-title p{ margin:.35rem 0 0; color:slategray; }
.cards-container{ display:grid; grid-template-columns:repeat(auto-fit,minmax(200px,1fr)); gap:1.25rem; margin-bottom:1.5rem; }
.stat-card{ background:#fff; padding:1.25rem; border-radius:12px; box-shadow:0 4px 20px rgba(0,0,0,.05); display:flex; align-items:center; transition:box-shadow .25s,transform .25s; }
.stat-card:hover{ box-shadow: 0 0 12px var(--brand), 0 0 24px rgba(24, 188, 156, 0.4); transform:translateY(-2px); }
.stat-card .icon{ font-size:1.4rem; padding:.9rem; border-radius:50%; margin-right:1rem; }
.stat-card .icon.income{ background:#e8f8f5; color:#1abc9c; } 
.stat-card .icon.dollar{ background:#eafaf1; color:#2ecc71; }
.stat-card .icon.calendar{ background:#eaf1fa; color:#3498db; }
.stat-card .icon.transactions{ background:#fceeea; color:#e67e22; }
.stat-card .icon.spent{ background:#f9eafc; color:#8e44ad; }
.stat-card .info p{ margin:0; color:slategray; font-size:.9rem; }
.stat-card .info h3{ margin:0; font-size:1.4rem; color:#000; }
.charts-container{ display:grid; grid-template-columns:2fr 1fr; gap:1.25rem; margin-bottom:1.5rem; }
.card{ background:#fff; padding:1.25rem; border-radius:12px; box-shadow:0 4px 20px rgba(0,0,0,.05); transition:box-shadow .25s; }
.card:hover{ box-shadow: 0 0 12px rgba(44, 62, 80, 0.2), 0 0 24px rgba(44, 62, 80, 0.1); }
.chart-card{ height:400px; display:flex; flex-direction:column; position:relative; padding:1rem; }
.chart-card canvas{ flex-grow:1; width:100%!important; height:100%!important; max-height:320px; object-fit:contain; }
.card h3{ margin:0 0 1rem 0; color:#000; }
.lists-container{ display:grid; grid-template-columns:1fr 1fr; gap:1.25rem; }
.recent-expenses ul, .upcoming-payments ul{ list-style:none; padding:0; margin:0; } 
.recent-expenses li, .upcoming-payments li{ display:flex; justify-content:space-between; align-items:center; padding:1rem 0; border-bottom:1px solid #eee; } 
.recent-expenses li:last-child, .upcoming-payments li:last-child{ border:none; } 
.payment-item-info p, .expense-item-info p{ margin:0; color:slategray; font-size:.9rem; } 
.payment-item-info h4, .expense-item-info h4{ margin:0; font-weight:500; color:#000; } 
.payment-item-amount, .expense-item-amount{ font-weight:600; font-size:1.05rem; color:#000; display:flex; align-items:center; gap:0.5rem; } 
.expense-category{ padding:.2rem .6rem; border-radius:6px; font-size:.8rem; color:#fff; margin-left:.5rem; }
.food{ background:orange; } .education{ background:purple; } .entertainment{ background:red; } .travel{ background:blue; } .shopping{ background:green; }
.view{ display:none; } 
#home-view.active { display: flex; flex-direction: column; align-items: center; width: 100%; }
.view.active{ display:block; }

#add-expense-form{ max-width:800px; } .form-group{ margin-bottom:1.25rem; } .form-section{ display:grid; grid-template-columns:1fr 1fr; gap:1.25rem; }
#add-expense-form label, #edit-expense-form label { display:block; margin-bottom:.5rem; font-weight:500; color:#000; }
#add-expense-form input,#add-expense-form select,#add-expense-form textarea,
#edit-expense-form input,#edit-expense-form select,#edit-expense-form textarea { width:100%; padding:.75rem; border:1px solid #ddd; border-radius:8px; box-sizing:border-box; font-family:'Poppins',sans-serif; background:#fff; }
#add-expense-form textarea, #edit-expense-form textarea { resize:vertical; min-height:80px; }
.expense-type-selector{ display:flex; gap:1rem; margin-bottom:1.25rem; }
.type-box{ flex:1; padding:1rem; border:1px solid #ddd; border-radius:8px; text-align:center; cursor:pointer; transition:.2s; background:#fff; }
.type-box.selected{ border-color:var(--brand); background:#f0faf8; box-shadow:0 0 0 2px var(--brand); }
.type-box i{ display:block; margin-bottom:.5rem; font-size:1.2rem; }
#add-expense-form .form-actions, #edit-expense-form .form-actions { display:flex; justify-content:flex-end; gap:1rem; margin-top:1.5rem; }
#add-expense-form button, #edit-expense-form button { padding:.75rem 1.5rem; border-radius:8px; border:none; cursor:pointer; font-weight:500; }
#add-expense-form .save-btn, #edit-expense-form .save-btn { background:var(--brand); color:#fff; }
#add-expense-form .cancel-btn, #edit-expense-form .cancel-btn { background:#ecf0f1; color:slategray; }
.table-container{ overflow-x:auto; }
.expenses-table{ width:100%; border-collapse:collapse; margin-top:1rem; }
.expenses-table th,.expenses-table td{ padding:1rem; text-align:left; border-bottom:1px solid #eee; }
.expenses-table th{ font-weight:600; color:#000; }
.expenses-table tbody tr:hover{ background:#f9f9f9; }
.overlay{ position:fixed; inset:0; background:rgba(0,0,0,.5); z-index:9; opacity:0; visibility:hidden; transition:opacity .25s, visibility .25s; }
.overlay.active{ opacity:1; visibility:visible; }
.budget-banner{ display:flex; align-items:center; gap:.5rem; background:#fff3cd; color:#664d03; border:1px solid #ffecb5; padding:.75rem 1rem; border-radius:10px; margin-bottom:1rem; }
.budget-banner.hidden{ display:none; }

.home-hero { width: 100%; max-width: 1000px; text-align: center; padding: 3rem 1.5rem 2rem; margin-bottom: 2rem; background: rgba(255,255,255,0.7); backdrop-filter: blur(10px); border-radius: 20px; box-shadow: 0 8px 32px 0 rgba(44, 62, 80, 0.1); border: 1px solid rgba(255, 255, 255, 0.9); }
.home-hero .hero-icon { font-size: 2.5rem; color: var(--brand); margin-bottom: 1rem; animation: bounceIcon 1.5s ease-in-out infinite; }
@keyframes bounceIcon { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-10px); } }
.home-hero h2 { margin: 0 0 .75rem 0; font-size: 2.8rem; color: var(--ink); font-weight: 700; } 
.home-hero h2 span { color: var(--brand); }
.home-hero .lead { font-size: 1.1rem; color: slategray; max-width: 700px; margin: 0 auto 1.5rem auto; }
.btn.btn-lg { padding: 0.8rem 2rem; font-size: 1.1rem; font-weight: 600; }
.home-summary { width: 100%; max-width: 1000px; margin-bottom: 2rem; }
.home-features-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 1.5rem; width: 100%; max-width: 1000px; margin-bottom: 2rem; } /* Reduced bottom margin to 2rem */
.feature-card { background: #fff; padding: 2rem 1.5rem; border-radius: 12px; text-align: center; box-shadow: 0 4px 20px rgba(0,0,0,.05); transition: box-shadow .25s,transform .25s; }
.feature-card:hover { transform: translateY(-5px); box-shadow: 0 0 12px var(--brand), 0 0 24px rgba(24, 188, 156, 0.4); }
.feature-card i { font-size: 2rem; color: var(--brand); margin-bottom: 1rem; }
.feature-card h3 { font-size: 1.25rem; color: var(--ink); margin-bottom: 0.5rem; }
.feature-card p { margin: 0; font-size: 0.95rem; color: slategray; }

.home-guide-box {
    width: 100%;
    max-width: 1000px;
    background: rgba(255,255,255,0.8);
    backdrop-filter: blur(10px);
    padding: 1.5rem 2rem;
    border-radius: 16px;
    border: 1px solid rgba(255,255,255,0.9);
    box-shadow: 0 4px 20px rgba(0,0,0,.05);
    display: flex;
    align-items: center;
    gap: 1.5rem;
    margin-bottom: 2.5rem; 
}
.home-guide-box .guide-icon {
    font-size: 2rem;
    color: var(--brand);
    background: #e8f8f5;
    width: 60px;
    height: 60px;
    display: grid;
    place-items: center;
    border-radius: 50%;
    flex-shrink: 0;
}
.home-guide-box h3 { margin: 0 0 0.5rem 0; color: var(--ink); }
.home-guide-box p { margin: 0; color: slategray; font-size: 0.95rem; line-height: 1.5; }
.hero-actions { display: flex; gap: 1rem; justify-content: center; margin-top: 1.5rem; }


.modal{ position:fixed; inset:0; display:grid; place-items:center; background:rgba(0,0,0,.45); z-index:20; opacity:0; visibility:hidden; transition:opacity .25s, visibility .25s; overflow-y: auto; }
#welcome-modal { background: #f4f7fa; }
#welcome-modal.show { opacity: 1; visibility: visible; background: #f4f7fa; }
.modal.show{ opacity:1; visibility:visible; }
.modal-dialog{ width:min(520px,92vw); background:#fff; border-radius:14px; padding:1rem 1rem 1.25rem; box-shadow:0 30px 80px rgba(0,0,0,.25); transform:translateY(20px) scale(.98); transition:transform .25s; position:relative; margin: 2rem auto; }
.modal.show .modal-dialog{ transform:translateY(0) scale(1); }
.modal-header h3{ margin:.25rem 0 .25rem; color:#000; }
.modal-subtitle{ margin:0; color:slategray; }
.modal-body .form-group{ margin-block:.9rem; }
.modal-body input[type="text"], .modal-body input[type="number"], .modal-body input[type="date"], .modal-body select { width:100%; padding:.75rem; border:1px solid #ddd; border-radius:10px; font-family:inherit; }
.modal-actions{ display:flex; gap:.75rem; justify-content:flex-end; margin-top:1rem; }
.btn{ padding:.75rem 1.2rem; border:none; border-radius:10px; cursor:pointer; font-weight:600; }
.btn.primary{ background:var(--brand); color:#fff; }
.btn.secondary{ background:#ecf0f1; color:#333; }
.btn.danger{ background:#e74c3c; color:#fff; }
.modal-close{ position:absolute; right:.75rem; top:.75rem; width:36px; height:36px; border:none; border-radius:10px; background:#f1f2f6; color:#333; cursor:pointer; display:grid; place-items:center; }
.delete-action-btn, .edit-action-btn { background: none; border: none; color: #333; cursor: pointer; font-size: 1.1rem; padding: 0; margin-left: 10px; }
.delete-action-btn { color: #e74c3c; }
.edit-action-btn { color: #3498db; }
.table-img-icon-group { display: flex; align-items: center; gap: 8px; }
.table-view-img-btn { color: var(--brand); cursor: pointer; font-size: 1.1rem; transition: transform 0.2s; }
.table-view-img-btn:hover { transform: scale(1.2); }
.table-edit-img-btn { color: slategray; cursor: pointer; font-size: 0.9rem; transition: color 0.2s; }
.table-edit-img-btn:hover { color: var(--ink); }
.table-no-img { color: #ddd; }
.bill-gallery { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 1rem; padding-top: 1rem; }
.bill-card { background: #fff; border-radius: 10px; overflow: hidden; box-shadow: 0 2px 10px rgba(0, 0, 0, 0.05); position: relative; cursor: pointer; transition: box-shadow .25s,transform .25s; }
.bill-card:hover { transform: translateY(-2px); box-shadow: 0 0 10px var(--brand), 0 0 20px rgba(24, 188, 156, 0.5); }
.bill-card img { width: 100%; height: 150px; object-fit: cover; display: block; }
.bill-card p { margin: 0; padding: .5rem; font-size: .8rem; color: slategray; text-align: center; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
#photo-modal { z-index: 30 !important; }
#photo-modal .modal-dialog { width: min(80vw, 800px); background: #000; padding: 0; }
#photo-modal .modal-dialog img { display: block; max-width: 100%; max-height: 80vh; object-fit: contain; margin: auto; }
#photo-modal .modal-close { position: absolute; right: -1rem; top: -1rem; background: rgba(255, 255, 255, 0.8); color: #000; z-index: 31; width: 40px; height: 40px; border-radius: 50%; }
.hidden { display: none !important; }
.upcoming-payments-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem; }
.payment-action-btn { background: none; border: none; color: #333; cursor: pointer; font-size: 1.1rem; transition: color 0.2s; }
.payment-action-btn.done-btn { color: #2ecc71; }
.payment-action-btn.delete-payment-btn { color: #e74c3c; margin-left: 0.25rem; }
.payment-action-btn:hover { color: #555; }
#edit-bill-photo-preview { width: 100%; max-width: 200px; height: auto; border-radius: 8px; border: 1px solid #ddd; margin-bottom: 0.75rem; cursor: pointer; }
.photo-actions { display: flex; gap: 0.5rem; }
.photo-actions .btn { padding: 0.5rem 1rem; font-size: 0.9rem; }
.form-note { font-size: 0.85rem; color: slategray; margin: 0.25rem 0 0 0; }
@keyframes fadeUp{ from{opacity:0; transform:translateY(12px);} to{opacity:1; transform:translateY(0);} }
.fade-in-up{ opacity:0; animation:fadeUp .5s ease forwards; animation-delay:var(--delay,.05s); }
.card-pop{ opacity:0; transform:translateY(10px) scale(.98); animation:fadeUp .5s ease forwards; animation-delay:var(--delay,.1s); }

/* ==============================================
    NEW MOBILE & RESPONSIVE STYLES START
==============================================
*/

/* --- Base Mobile Nav (Hidden on Desktop) --- */
.mobile-bottom-nav {
    display: none; /* Hidden by default */
    position: fixed;
    bottom: 0;
    left: 0;
    width: 100%;
    height: 70px;
    background: #ffffff;
    box-shadow: 0 -2px 10px rgba(0,0,0,0.1);
    z-index: 100;
    align-items: stretch;
}
.mobile-nav-link {
    flex: 1;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    text-decoration: none;
    color: slategray;
    font-size: 0.75rem;
    gap: 4px;
    transition: color 0.2s;
    position: relative;
}
.mobile-nav-link i {
    font-size: 1.25rem;
}
.mobile-nav-link.active {
    color: var(--brand);
}
/* --- Floating Action Button (FAB) for Add Expense --- */
.mobile-nav-link.add-expense-fab {
    flex-grow: 0;
    width: 60px;
    height: 60px;
    background: var(--brand);
    color: white;
    border-radius: 50%;
    transform: translateY(-25px);
    box-shadow: 0 4px 15px rgba(24, 188, 156, 0.4);
    border: 3px solid white;
    font-size: 1.5rem;
}
.mobile-nav-link.add-expense-fab i {
    font-size: 1.5rem;
}
.mobile-nav-link.add-expense-fab span {
    display: none; /* No text for FAB */
}

/* --- Responsive Media Queries --- */

/* --- Tablet & Large Phone (992px) ---
  This is the main breakpoint.
  - Hides desktop sidebar
  - Shows mobile bottom nav
  - Adjusts main layout padding
  - Resizes top bar
*/
@media (max-width:992px){
  /* Add padding to body for the fixed bottom nav */
  body.layout {
      padding-bottom: 70px;
  }
  
  /* Hide desktop sidebar and its toggle button */
  .sidebar{ display: none; }
  .menu-toggle-btn{ display:none; }
  
  /* Show mobile bottom nav */
  .mobile-bottom-nav {
      display: flex;
  }
  
  /* Adjust main content padding */
  .main-content{ padding: 1rem 1rem 1.5rem 1rem; }
  
  /* Make top bar responsive */
  .right-actions {
      flex-wrap: wrap;
      justify-content: center;
      gap: 0.5rem;
      width: 100%;
  }
  .filter-controls {
      flex-basis: 100%;
      justify-content: center;
      margin-bottom: 0.5rem;
      padding: 0.2rem;
  }
  .filter-btn {
      padding: 0.4rem 0.8rem;
      font-size: 0.9rem;
  }
  .topbar-actions-group {
      flex-grow: 1;
      display: flex;
      justify-content: space-around;
      gap: 0.5rem;
      width: 100%;
  }
  .topbar-actions-group .ghost-btn,
  .topbar-actions-group .add-btn {
      padding: 0.5rem 0.75rem;
      font-size: 0.85rem;
      flex-grow: 1;
      text-align: center;
      justify-content: center;
  }
  .header-title h1 {
      font-size: 1.5rem;
  }
  
  .home-hero h2 { font-size: 1.8rem; } 
  .home-hero .lead { font-size: 1rem; } 
  .home-hero { padding: 2rem 1rem; }
  .home-guide-box { flex-direction: column; text-align: center; padding: 1.5rem; }
  .hero-actions { flex-direction: column; }
}

/* --- Medium Phone (768px) ---
  - Stacks charts, lists, and form sections
  - Transforms the "All Expenses" table into a card view
*/
@media (max-width:768px){ 
  .form-section{ grid-template-columns:1fr; } 
  .lists-container { grid-template-columns: 1fr; } 
  .charts-container { grid-template-columns: 1fr; } 
  .home-features-grid { grid-template-columns: 1fr; } 

  /* --- Responsive Table (Card View) --- */
  .expenses-table {
      border: 0;
  }
  .expenses-table thead {
      display: none; /* Hide table headers */
  }
  .expenses-table tr {
      display: block;
      margin-bottom: 1rem;
      border-radius: 12px;
      box-shadow: 0 4px 20px rgba(0,0,0,.05);
      background: #fff;
      border: 1px solid rgba(0,0,0,0.05);
      overflow: hidden; /* To contain the td borders */
  }
  .expenses-table td {
      display: block;
      text-align: right; /* Align value to the right */
      font-size: 0.95rem;
      padding: 0.75rem 1rem;
      padding-left: 50%; /* Make space for the label */
      position: relative;
      border-bottom: 1px solid #f0f0f0;
  }
  .expenses-table td:last-child {
      border-bottom: 0;
  }
  /* Use data-label to create a "header" for each cell */
  .expenses-table td::before {
      content: attr(data-label);
      position: absolute;
      left: 1rem;
      width: 45%;
      text-align: left;
      font-weight: 600;
      color: #333;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
  }
  
  /* --- Special Card View Cell Styling --- */
  .expenses-table td[data-label="Description"] {
      font-weight: 600;
      color: var(--ink);
  }
  .expenses-table td[data-label="Amount"] {
      font-weight: 700;
      font-size: 1.1rem;
      color: var(--brand);
  }
  .expenses-table td[data-label="Action"] {
      padding-left: 1rem;
      text-align: center;
      background: #fdfdfd;
  }
  .expenses-table td[data-label="Action"]::before {
      display: none; /* No label for action buttons */
  }
  .expenses-table td[data-label="Image"]::before {
      padding-top: 2px;
  }
  .expenses-table td[data-label="Image"] {
      text-align: right;
      padding-top: 12px;
      padding-bottom: 12px;
  }
  .table-img-icon-group {
      justify-content: flex-end; /* Align icons to the right */
  }
}

/* --- Small Phone (480px) ---
  - Stacks stat cards
  - Adjusts modal and hero sizing
*/
@media (max-width: 480px) {
    .cards-container {
        grid-template-columns: 1fr;
    }
    .home-hero h2 {
        font-size: 1.6rem;
    }
    .home-hero .lead {
        font-size: 0.9rem;
    }
    .modal-dialog {
        width: 95vw;
        margin: 1rem auto;
    }
    .type-box {
        padding: 0.75rem;
    }
    .filter-btn {
        padding: 0.4rem 0.6rem;
        font-size: 0.8rem;
    }
    .btn.btn-lg {
        width: 100%;
    }
    .hero-actions {
        width: 100%;
    }
}
"""

# --- JavaScript Content (Combined script.js) ---
JS_CONTENT = """
// ==== State ====
// Global state variables, will be populated on load from server
var userName = 'User'; 
var allExpenses = [];
var budgets = {}; 
var incomes = {}; 
var upcomingPayments = []; 
var allBillPhotos = []; 
var spendingTrendChart, categoriesChart;
var expenseIdToDelete = null; 
var paymentIdToDelete = null;
var expenseIdToEdit = null; 

// ==== DOM ====
var dashboardTitle = document.getElementById('dashboard-title');
var dashboardSubtitle = document.getElementById('dashboard-subtitle');

var thisMonthSpent = document.getElementById('this-month-spent');
var monthlyIncome = document.getElementById('monthly-income'); 
var remainingBalance = document.getElementById('remaining-balance'); 
var dailyAverage = document.getElementById('daily-average');
var recentExpensesList = document.getElementById('recent-expenses-list');
var upcomingPaymentsList = document.getElementById('upcoming-payments-list'); 

var homeThisMonth = document.getElementById('home-this-month');
var homeThisMonthIncome = document.getElementById('home-this-month-income'); 
var homeIncomeRemark = document.getElementById('home-income-remark'); 
var homeDailyAvg = document.getElementById('home-daily-avg');
var homeBalance = document.getElementById('home-balance'); 
var homeBudgetRemark = document.getElementById('home-budget-remark');

var filterControlsGroup = document.getElementById('filter-controls-group'); 
var setIncomeBtn = document.getElementById('set-income-btn'); 
var setBudgetBtn = document.getElementById('set-budget-btn'); 
var headerAddBtn = document.getElementById('header-add-btn'); 
var filterButtons = document.querySelectorAll('.filter-btn');
var navLinks = document.querySelectorAll('.sidebar-nav a');
var views = document.querySelectorAll('.view');

var addExpenseForm = document.getElementById('add-expense-form');
var allExpensesTbody = document.getElementById('all-expenses-tbody');
var cancelBtn = document.querySelector('#add-expense-form .cancel-btn');
var expenseTypeBoxes = document.querySelectorAll('.type-box');
var expenseTypeInput = document.getElementById('expense-type');
var expenseDateInput = document.getElementById('expense-date');

var sidebar = document.getElementById('sidebar');
var collapseToggle = document.getElementById('collapse-toggle');
var mobileNav = document.querySelector('.mobile-bottom-nav');
var mobileNavLinks = document.querySelectorAll('.mobile-nav-link');

var budgetBanner = document.getElementById('budget-banner');
var budgetBannerText = document.getElementById('budget-banner-text');

// Budget modal 
var budgetModal = document.getElementById('budget-modal');
var budgetMonthInput = document.getElementById('budget-month');
var budgetAmountInput = document.getElementById('budget-amount');
var budgetForm = document.getElementById('budget-form');
var budgetModalClose = document.getElementById('budget-modal-close');
var budgetCancel = document.getElementById('budget-cancel');

// Income modal 
var incomeModal = document.getElementById('income-modal');
var incomeMonthInput = document.getElementById('income-month');
var incomeAmountInput = document.getElementById('income-amount');
var incomeForm = document.getElementById('income-form');
var incomeModalClose = document.getElementById('income-modal-close');
var incomeCancel = document.getElementById('income-cancel');

// Upcoming Payment modal 
var addPaymentModal = document.getElementById('add-payment-modal');
var addPaymentForm = document.getElementById('add-payment-form');
var paymentDescInput = document.getElementById('payment-desc');
var paymentAmountInput = document.getElementById('payment-amount');
var paymentDateInput = document.getElementById('payment-date');
var addPaymentModalClose = document.getElementById('add-payment-modal-close');
var paymentCancel = document.getElementById('payment-cancel');
var addPaymentBtn = document.getElementById('add-payment-btn');
var paymentRepeatCheckbox = document.getElementById('payment-repeat'); 
var repeatAfterGroup = document.getElementById('repeat-after-group'); 
var paymentRepeatDaysInput = document.getElementById('payment-repeat-days'); 

// Welcome modal 
var welcomeModal = document.getElementById('welcome-modal');
var welcomeForm = document.getElementById('welcome-form');
var userNameInput = document.getElementById('user-name-input');
var userNameDisplay = document.getElementById('user-name-display');
var sidebarAvatarInitial = document.getElementById('sidebar-avatar-initial');
var renameBtn = document.getElementById('rename-btn'); 

// Delete modals
var deleteModal = document.getElementById('delete-modal');
var deleteModalClose = document.getElementById('delete-modal-close');
var deleteCancel = document.getElementById('delete-cancel');
var deleteConfirm = document.getElementById('delete-confirm');
var expenseToDeleteInfo = document.getElementById('expense-to-delete-info');

var deletePaymentModal = document.getElementById('delete-payment-modal');
var deletePaymentModalClose = document.getElementById('delete-payment-modal-close');
var deletePaymentCancel = document.getElementById('delete-payment-cancel');
var deletePaymentConfirm = document.getElementById('delete-payment-confirm');
var paymentToDeleteInfo = document.getElementById('payment-to-delete-info');

// Photo modal
var photoModal = document.getElementById('photo-modal');
var photoModalClose = document.getElementById('photo-modal-close');
var photoModalImage = document.getElementById('photo-modal-image');

var billPhotoUploadInput = document.getElementById('bill-photo-upload'); 
var billGallery = document.getElementById('bill-gallery');

// Edit modal
var editExpenseModal = document.getElementById('edit-expense-modal');
var editExpenseModalClose = document.getElementById('edit-expense-modal-close');
var editExpenseCancel = document.getElementById('edit-expense-cancel');
var editExpenseForm = document.getElementById('edit-expense-form');
var editExpenseIdInput = document.getElementById('edit-expense-id');
var editExpenseTypeSelector = document.getElementById('edit-expense-type-selector');
var editExpenseTypeInput = document.getElementById('edit-expense-type');
var editExpenseAmountInput = document.getElementById('edit-expense-amount');
var editExpenseCategoryInput = document.getElementById('edit-expense-category');
var editExpenseDescInput = document.getElementById('edit-expense-desc');
var editExpenseDateInput = document.getElementById('edit-expense-date');
var editPaymentMethodInput = document.getElementById('edit-payment-method');
var editMoodInput = document.getElementById('edit-mood');
var editLocationInput = document.getElementById('edit-location');
var editPhotoManager = document.getElementById('edit-photo-manager');
var editPhotoPreviewContainer = document.getElementById('edit-photo-preview-container');
var editBillPhotoPreview = document.getElementById('edit-bill-photo-preview');
var editViewPhotoBtn = document.getElementById('edit-view-photo-btn');
var editDeletePhotoBtn = document.getElementById('edit-delete-photo-btn');
var editPhotoUploadContainer = document.getElementById('edit-photo-upload-container');
var editBillPhotoUploadInput = document.getElementById('edit-bill-photo-upload');


// ==== Helpers ====
function ymKey(dateObj){ return `${dateObj.getFullYear()}-${String(dateObj.getMonth()+1).padStart(2,'0')}`; }
function getCurrentMonthKey(){ return ymKey(new Date()); }
function getBudgetForMonth(key){ return budgets[key] || null; }
function setBudgetForMonth(key, amount){ budgets[key]=amount; }

function getIncomeForMonth(key){ return incomes[key] || null; } 
function setIncomeForMonth(key, amount){ incomes[key]=amount; } 

function moodLabel(mood){ return mood||''; }
function formatMonthLabel(d){ const month=d.toLocaleString('default',{month:'long'}); return `${month} ${d.getFullYear()}`; }
function isMobile(){ return window.matchMedia('(max-width: 992px)').matches; }

function updateUserNameDisplay() { 
    if (userNameDisplay) userNameDisplay.textContent = userName; 
    if (sidebarAvatarInitial) sidebarAvatarInitial.textContent = userName.charAt(0).toUpperCase(); 
}

function showWelcomeModal(isRename = false) { 
    if (welcomeModal) { welcomeModal.classList.add('show'); welcomeModal.setAttribute('aria-hidden', 'false'); }
    if (isRename && userName !== 'User') { userNameInput.value = userName; } else { userNameInput.value = ''; }
    userNameInput.focus();
}
function hideWelcomeModal() { if (welcomeModal) welcomeModal.classList.remove('show'); welcomeModal.setAttribute('aria-hidden', 'true'); }
function addDays(dateStr, days) { const date = new Date(dateStr); date.setDate(date.getDate() + days); return date.toISOString().split('T')[0]; }

// ==== API Functions ====
async function callApi(url, method = 'GET', data = null) {
    const options = {
        method: method,
        headers: {
            'Content-Type': 'application/json',
        },
    };
    if (data) {
        options.body = JSON.stringify(data);
    }

    try {
        const response = await fetch(url, options);
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || `API call failed with status: ${response.status}`);
        }
        return await response.json();
    } catch (error) {
        console.error("API Error:", error);
        alert(`An error occurred: ${error.message}`);
        return null;
    }
}

async function loadData() {
    const data = await callApi('/api/data', 'GET');
    if (data) {
        userName = data.userName || 'User';
        allExpenses = data.allExpenses || [];
        budgets = data.budgets || {};
        incomes = data.incomes || {};
        upcomingPayments = data.upcomingPayments || [];
        allBillPhotos = data.allBillPhotos || [];
        return true;
    }
    return false;
}

async function saveSetting(key, value) {
    const result = await callApi('/api/settings', 'POST', { key: key, value: value });
    return result && result.success;
}

// ==== Photo/File Helpers ====

function fileToDataUrl(file) {
    return new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(reader.result);
        reader.onerror = reject;
        reader.readAsDataURL(file);
    });
}

function populateBillPhotosGallery() {
    billGallery.innerHTML = '';
    if (!allBillPhotos.length) { billGallery.innerHTML = '<p style="grid-column: 1 / -1; text-align: center;">No bill photos uploaded yet. Add an expense to include a photo!</p>'; return; }
    const sortedPhotos = [...allBillPhotos].sort((a, b) => b.id - a.id);
    sortedPhotos.forEach(photo => {
        const card = document.createElement('div'); card.className = 'bill-card fade-in-up'; card.dataset.dataurl = photo.dataUrl; 
        card.innerHTML = `<img src="${escapeHtml(photo.dataUrl)}" alt="${escapeHtml(photo.description)}"><p title="${escapeHtml(photo.description)}">${escapeHtml(photo.description)}</p>`;
        billGallery.appendChild(card);
    });
    billGallery.querySelectorAll('.bill-card').forEach(card => { card.addEventListener('click', function() { showPhotoModal(this.dataset.dataurl); }); });
}

// ==== Payment Functions (FIXED) ====

function showAddPaymentModal() {
    addPaymentModal.classList.add('show'); addPaymentModal.setAttribute('aria-hidden', 'false');
    paymentDateInput.value = new Date().toISOString().split('T')[0]; 
    paymentRepeatCheckbox.checked = false; repeatAfterGroup.classList.add('hidden');
    paymentRepeatDaysInput.disabled = true; paymentRepeatDaysInput.removeAttribute('required'); paymentRepeatDaysInput.value = '';
    paymentDescInput.focus();
}
function hideAddPaymentModal() { addPaymentModal.classList.remove('show'); addPaymentModal.setAttribute('aria-hidden', 'true'); addPaymentForm.reset(); }

async function handleAddPayment(e) {
    e.preventDefault();
    const isRepeating = paymentRepeatCheckbox.checked ? 1 : 0;
    const repeatDays = isRepeating ? parseInt(paymentRepeatDaysInput.value) : 0;
    if (isRepeating && (!repeatDays || repeatDays <= 0)) { alert('Please enter a valid number of days to repeat.'); paymentRepeatDaysInput.focus(); return; }
    
    const paymentData = { 
        desc: paymentDescInput.value, 
        amount: parseFloat(paymentAmountInput.value), 
        date: paymentDateInput.value, 
        isRepeating: isRepeating, 
        repeatDays: repeatDays 
    };
    
    const result = await callApi('/api/payment', 'POST', paymentData);
    
    if (result && result.success) { 
        // Reload all data from server to synchronize state
        const dataLoaded = await loadData();
        
        if (dataLoaded) {
            populateUpcomingPayments(); 
            hideAddPaymentModal(); 
        }
    }
}

async function handlePaymentDone(id) { 
    const index = upcomingPayments.findIndex(p => p.id === id);
    if (index > -1) {
        const paidPayment = upcomingPayments[index];
        const newExpenseData = { 
            date: paidPayment.date, 
            desc: paidPayment.desc, 
            cat: 'Other', 
            amount: paidPayment.amount, 
            type: 'personal', 
            paymentMethod: 'Bank Transfer', 
            location: 'Scheduled Payment', 
            mood: '😌 Satisfied', 
            billPhoto: 0
        };

        // 1. Add Expense to server
        const expenseResult = await callApi('/api/expense', 'POST', newExpenseData);
        if (!expenseResult || !expenseResult.success) return;
        
        // 2. Manage Payment on server
        if (paidPayment.isRepeating && paidPayment.repeatDays > 0) {
            // Update to next date
            const nextDate = addDays(paidPayment.date, paidPayment.repeatDays);
            const paymentUpdateData = { ...paidPayment, date: nextDate };
            const updateResult = await callApi('/api/payment', 'PUT', paymentUpdateData);
            if (!updateResult || !updateResult.success) return;
        } else { 
            // Delete one-time payment
            const deleteResult = await callApi('/api/payment', 'DELETE', { id: id });
            if (!deleteResult || !deleteResult.success) return;
        }
        
        // 3. Reload all data from server to synchronize state
        const dataLoaded = await loadData();
        
        if (dataLoaded) {
            // 4. Update UI
            populateUpcomingPayments(); 
            const activeFilter = document.querySelector('.filter-btn.active')?.dataset.filter || 'all';
            populateDashboard(activeFilter); 
            updateHomeSummary();
        } else {
            alert("Payment recorded, but failed to reload data from server.");
        }
    }
}

function populateUpcomingPayments() {
    upcomingPaymentsList.innerHTML = '';
    const sortedPayments = [...upcomingPayments].sort((a, b) => new Date(a.date) - new Date(b.date));
    if (!sortedPayments.length) { upcomingPaymentsList.innerHTML = '<li>No upcoming payments scheduled.</li>'; return; }
    sortedPayments.forEach(payment => {
        const repeatTag = payment.isRepeating ? `(Repeats every ${payment.repeatDays} days)` : '';
        const li = document.createElement('li');
        li.innerHTML = `<div class="payment-item-info"><h4>${escapeHtml(payment.desc)}</h4><p>Due: ${escapeHtml(payment.date)} ${repeatTag}</p></div><div class="payment-item-amount">₹${Number(payment.amount).toFixed(2)}<button class="payment-action-btn done-btn" data-id="${payment.id}" title="Mark as Paid"><i class="fas fa-check-circle"></i></button><button class="payment-action-btn delete-payment-btn" data-id="${payment.id}" title="Delete Payment"><i class="fas fa-trash"></i></button></div>`;
        upcomingPaymentsList.appendChild(li);
    });
    upcomingPaymentsList.querySelectorAll('.done-btn').forEach(btn => { btn.addEventListener('click', function() { handlePaymentDone(parseFloat(this.dataset.id)); }); });
    upcomingPaymentsList.querySelectorAll('.delete-payment-btn').forEach(btn => { btn.addEventListener('click', function() { const id = parseFloat(this.dataset.id); const payment = upcomingPayments.find(p => p.id === id); if (payment) { showDeletePaymentModal(payment); } }); });
}

// ==== Income/Budget Modal Functions ====

function showIncomeModal(isForced = false) {
    const now = new Date(); const monthKey = getCurrentMonthKey(); const existingIncome = getIncomeForMonth(monthKey);
    if (!isForced && existingIncome !== null) return;
    incomeMonthInput.value = formatMonthLabel(now); incomeAmountInput.value = existingIncome != null ? Number(existingIncome) : '';
    incomeModal.classList.add('show'); incomeModal.setAttribute('aria-hidden', 'false'); incomeAmountInput.focus();
    if (existingIncome !== null) { incomeModalClose.style.display = 'grid'; incomeCancel.style.display = 'inline-block'; } else { incomeModalClose.style.display = 'none'; incomeCancel.style.display = 'none'; }
}
function hideIncomeModal() { incomeModal.classList.remove('show'); incomeModal.setAttribute('aria-hidden', 'true'); }

function showBudgetModal(){ 
    const now=new Date(); budgetMonthInput.value=formatMonthLabel(now); 
    const bk=getCurrentMonthKey(); const existing=getBudgetForMonth(bk); 
    budgetAmountInput.value=existing!=null?Number(existing):''; 
    budgetModal.classList.add('show'); budgetModal.setAttribute('aria-hidden','false'); budgetAmountInput.focus(); 
}
function hideBudgetModal(){ budgetModal.classList.remove('show'); budgetModal.setAttribute('aria-hidden','true'); }


// ==== Expense Deletion (Modified for API) ====

function showDeleteModal(expense) { 
    expenseIdToDelete = expense.id; 
    expenseToDeleteInfo.textContent = `${expense.desc} (${expense.cat}) - ₹${Number(expense.amount).toFixed(2)} on ${expense.date}`; 
    deleteModal.classList.add('show'); 
    deleteModal.setAttribute('aria-hidden', 'false'); 
}
function hideDeleteModal() { 
    deleteModal.classList.remove('show'); 
    deleteModal.setAttribute('aria-hidden', 'true'); 
    expenseIdToDelete = null; 
}
async function handleDeleteExpense() {
    if (expenseIdToDelete !== null) {
        const result = await callApi('/api/expense', 'DELETE', { id: expenseIdToDelete });

        if (result && result.success) {
            // Reload all data from server to synchronize state
            const dataLoaded = await loadData();
            
            if (dataLoaded) {
                hideDeleteModal(); 
                const activeFilter = document.querySelector('.filter-btn.active')?.dataset.filter || 'all';
                updateHomeSummary();
                if (document.getElementById('dashboard-view').classList.contains('active')) { populateDashboard(activeFilter); } 
                else if (document.getElementById('all-expenses-view').classList.contains('active')) { populateAllExpensesTable(activeFilter); }
                else if (document.getElementById('bill-photos-view').classList.contains('active')) { populateBillPhotosGallery(); }
            }
        }
    }
}

// ==== Payment Deletion (Modified for API) ====

function showDeletePaymentModal(payment) { 
    paymentIdToDelete = payment.id; 
    const repeatTag = payment.isRepeating ? `(Repeats every ${payment.repeatDays} days)` : ''; 
    paymentToDeleteInfo.textContent = `${escapeHtml(payment.desc)} (₹${Number(payment.amount).toFixed(2)}) on ${escapeHtml(payment.date)} ${repeatTag}`; 
    deletePaymentModal.classList.add('show'); 
    deletePaymentModal.setAttribute('aria-hidden', 'false'); 
}
function hideDeletePaymentModal() { 
    deletePaymentModal.classList.remove('show'); 
    deletePaymentModal.setAttribute('aria-hidden', 'true'); 
    paymentIdToDelete = null; 
}

async function handlePaymentDeleteConfirm() { 
    if (paymentIdToDelete !== null) { 
        const result = await callApi('/api/payment', 'DELETE', { id: paymentIdToDelete });
        
        if (result && result.success) {
            // Reload data from server to synchronize state
            const dataLoaded = await loadData();
            
            if (dataLoaded) {
                populateUpcomingPayments(); 
                hideDeletePaymentModal(); 
            }
        }
    } 
}

// ==== Photo modal functions ====
function showPhotoModal(dataUrl) { photoModalImage.src = dataUrl; photoModal.classList.add('show'); photoModal.setAttribute('aria-hidden', 'false'); }
function hidePhotoModal() { photoModal.classList.remove('show'); photoModal.setAttribute('aria-hidden', 'true'); photoModalImage.src = ''; }

// ==== Edit Modal Functions ====

function showEditModal(expenseId) {
    const expense = allExpenses.find(e => e.id === expenseId); if (!expense) return;
    expenseIdToEdit = expenseId;
    editExpenseIdInput.value = expense.id; editExpenseAmountInput.value = expense.amount; editExpenseCategoryInput.value = expense.cat;
    editExpenseDescInput.value = expense.desc; editExpenseDateInput.value = expense.date; editPaymentMethodInput.value = expense.paymentMethod;
    editMoodInput.value = expense.mood; editLocationInput.value = expense.location || '';
    editExpenseTypeInput.value = expense.type;
    editExpenseTypeSelector.querySelectorAll('.type-box').forEach(box => { if (box.dataset.type === expense.type) { box.classList.add('selected'); } else { box.classList.remove('selected'); } });
    
    const photo = allBillPhotos.find(p => p.expenseId === expenseId);
    if (expense.billPhoto && photo) { 
        editBillPhotoPreview.src = photo.dataUrl; 
        editPhotoPreviewContainer.classList.remove('hidden'); 
        editPhotoUploadContainer.classList.add('hidden'); 
    } 
    else { 
        editPhotoPreviewContainer.classList.add('hidden'); 
        editPhotoUploadContainer.classList.remove('hidden'); 
        editBillPhotoUploadInput.value = ''; 
    }
    editExpenseModal.classList.add('show'); editExpenseModal.setAttribute('aria-hidden', 'false');
}
function hideEditModal() { expenseIdToEdit = null; editExpenseForm.reset(); editExpenseModal.classList.remove('show'); editExpenseModal.setAttribute('aria-hidden', 'true'); }

async function handleEditExpenseSubmit(e) {
    e.preventDefault(); if (!expenseIdToEdit) return;
    const expenseIndex = allExpenses.findIndex(e => e.id === expenseIdToEdit); if (expenseIndex === -1) return;
    const expense = allExpenses[expenseIndex];

    const files = editBillPhotoUploadInput.files;
    let photoDataUrl = null;

    if (files && files.length > 0) { 
        photoDataUrl = await fileToDataUrl(files[0]);
    } 
    else if (expense.billPhoto) {
        const photo = allBillPhotos.find(p => p.expenseId === expenseIdToEdit);
        if (photo) {
            photoDataUrl = photo.dataUrl;
        }
    }

    const updatedExpenseData = {
        id: expenseIdToEdit,
        date: editExpenseDateInput.value, 
        desc: editExpenseDescInput.value, 
        cat: editExpenseCategoryInput.value,
        amount: parseFloat(editExpenseAmountInput.value), 
        type: editExpenseTypeInput.value, 
        paymentMethod: editPaymentMethodInput.value,
        location: editLocationInput.value, 
        mood: editMoodInput.value,
        billPhoto: photoDataUrl ? 1 : 0, 
        photoDataUrl: photoDataUrl
    };
    
    const result = await callApi('/api/expense', 'PUT', updatedExpenseData);

    if (result && result.success) {
        // Reload all data from server to synchronize state
        const dataLoaded = await loadData();
            
        if (dataLoaded) {
            hideEditModal();
            const activeFilter = document.querySelector('.filter-btn.active')?.dataset.filter || 'all';
            if (document.getElementById('dashboard-view').classList.contains('active')) { populateDashboard(activeFilter); } 
            else if (document.getElementById('all-expenses-view').classList.contains('active')) { populateAllExpensesTable(activeFilter); }
            if (document.getElementById('bill-photos-view').classList.contains('active')) { populateBillPhotosGallery(); }
            updateHomeSummary();
        }
    }
}

async function handleDeletePhotoInEditModal() {
    if (!expenseIdToEdit) return;
    const expense = allExpenses.find(e => e.id === expenseIdToEdit); if (!expense) return;
    
    const result = await callApi('/api/expense', 'PUT', { ...expense, id: expenseIdToEdit, billPhoto: 0, photoDataUrl: null });

    if (result && result.success) {
        // Reload all data from server to synchronize state
        const dataLoaded = await loadData();
            
        if (dataLoaded) {
            editPhotoPreviewContainer.classList.add('hidden'); 
            editPhotoUploadContainer.classList.remove('hidden'); 
            editBillPhotoUploadInput.value = '';
            if (document.getElementById('bill-photos-view').classList.contains('active')) { populateBillPhotosGallery(); }
        }
    }
}
function handleViewPhotoInEditModal() { if (!expenseIdToEdit) return; const photo = allBillPhotos.find(p => p.expenseId === expenseIdToEdit); if (photo) { showPhotoModal(photo.dataUrl); } }


// ==== Core UI Logic ====
function switchView(viewId){
  views.forEach(v=>v.classList.remove('active')); 
  navLinks.forEach(a=>a.classList.remove('active'));
  mobileNavLinks.forEach(a=>a.classList.remove('active')); 

  const activeView = document.getElementById(viewId+'-view'); 
  const activeLink = document.querySelector(`.sidebar-nav a[data-view="${viewId}"]`); 
  const activeMobileLink = document.querySelector(`.mobile-nav-link[data-view="${viewId}"]`); 

  if(activeView) activeView.classList.add('active'); 
  if(activeLink) activeLink.classList.add('active');
  if(activeMobileLink) activeMobileLink.classList.add('active'); 

  updateTopBarActions(viewId); 
  const currentFilter = document.querySelector('.filter-btn.active');
  if (currentFilter && currentFilter.dataset.filter !== 'all' && viewId !== 'dashboard' && viewId !== 'all-expenses') { currentFilter.classList.remove('active'); document.querySelector('.filter-btn[data-filter="all"]').classList.add('active'); }
  if(viewId==='home'){ dashboardTitle.textContent='Home'; dashboardSubtitle.textContent=`Welcome to Spendlens, ${userName}!`; updateHomeSummary(); }
  else if(viewId==='dashboard'){ dashboardTitle.textContent='Financial Dashboard'; const now=new Date(); dashboardSubtitle.textContent=`${now.toLocaleString('default',{month:'long'})} ${now.getFullYear()} • A lens to view your spending habits`; const activeFilter = document.querySelector('.filter-btn.active')?.dataset.filter || 'all'; populateDashboard(activeFilter); populateUpcomingPayments(); }
  else if(viewId==='add-expense'){ dashboardTitle.textContent='Add Expense'; dashboardSubtitle.textContent='Record a new transaction'; expenseDateInput.value=new Date().toISOString().split('T')[0]; const monthKey = getCurrentMonthKey(); if (getIncomeForMonth(monthKey) === null) { showIncomeModal(true); } }
  else if(viewId==='all-expenses'){ dashboardTitle.textContent='All Expenses'; dashboardSubtitle.textContent='Browse every recorded transaction'; const activeFilter = document.querySelector('.filter-btn.active')?.dataset.filter || 'all'; populateAllExpensesTable(activeFilter); }
  else if(viewId==='bill-photos'){ dashboardTitle.textContent='Bill Photos'; dashboardSubtitle.textContent='Manage your receipts and bills'; populateBillPhotosGallery(); } 

}

function updateHomeSummary(){
  const now = new Date(); const m = now.getMonth(); const y = now.getFullYear(); const monthKey=getCurrentMonthKey();
  const thisMonthExpenses = allExpenses.filter(e=>{ const d=new Date(e.date); return d.getMonth()===m && d.getFullYear()===y; });
  const thisMonthTotal = thisMonthExpenses.reduce((s,e)=>s+Number(e.amount||0),0);
  const daysInMonth = new Date(y, m+1, 0).getDate(); const dailyAvg = daysInMonth? thisMonthTotal/daysInMonth : 0;
  const income = getIncomeForMonth(monthKey); const balance = income != null ? income - thisMonthTotal : null; 
  
  const heroEmpty = document.getElementById('home-hero-empty');
  const heroActive = document.getElementById('home-hero-active');
  const summarySection = document.getElementById('home-summary-section');

  if (allExpenses.length === 0) {
      heroEmpty.classList.remove('hidden');
      heroActive.classList.add('hidden');
      summarySection.classList.add('hidden');
  } else {
      heroEmpty.classList.add('hidden');
      heroActive.classList.remove('hidden');
      summarySection.classList.remove('hidden');
  }

  homeThisMonth.textContent = `₹${thisMonthTotal.toFixed(2)}`; homeDailyAvg.textContent = `₹${dailyAvg.toFixed(2)}`;
  if (income != null) { homeThisMonthIncome.textContent = `₹${Number(income).toFixed(2)}`; homeIncomeRemark.textContent = 'Total Income'; homeBalance.textContent = `₹${balance.toFixed(2)}`; } else { homeThisMonthIncome.textContent = '—'; homeIncomeRemark.textContent = 'Tap "Set Income" to start'; homeBalance.textContent = '—'; }
  const budget = getBudgetForMonth(monthKey); if(budget!=null){ homeBudgetRemark.textContent = thisMonthTotal <= Number(budget) ? `Budget: ₹${Number(budget).toFixed(2)}` : `Budget exceeded by: ₹${(thisMonthTotal - budget).toFixed(2)}`; } else { homeBudgetRemark.textContent='Tap “Set Budget” to start'; }
}

function populateDashboard(filter){
  let filtered=allExpenses; if(filter==='personal') filtered=allExpenses.filter(e=>e.type==='personal'); if(filter==='organization') filtered=allExpenses.filter(e=>e.type==='organization');
  const now=new Date(); const cm=now.getMonth(); const cy=now.getFullYear(); const monthKey=getCurrentMonthKey(); const daysInMonth=new Date(cy,cm+1,0).getDate();
  const thisMonthExpenses = filtered.filter(e=>{ const d=new Date(e.date); return d.getMonth()===cm && d.getFullYear()===cy; });
  const thisMonthTotal = thisMonthExpenses.reduce((s,e)=>s+Number(e.amount||0),0); const dailyAvg = daysInMonth? thisMonthTotal/daysInMonth : 0;
  const income = getIncomeForMonth(monthKey) || 0; const balance = income - thisMonthTotal;
  monthlyIncome.textContent = `₹${Number(income).toFixed(2)}`; thisMonthSpent.textContent=`₹${thisMonthTotal.toFixed(2)}`; dailyAverage.textContent=`₹${dailyAvg.toFixed(2)}`; remainingBalance.textContent=`₹${balance.toFixed(2)}`;
  const budget=getBudgetForMonth(monthKey); if(budget!=null && thisMonthTotal>Number(budget)){ budgetBannerText.textContent = `Alert: You’ve crossed your ${now.toLocaleString('default',{month:'long'})} ${cy} budget of ₹${Number(budget).toFixed(2)}.`; budgetBanner.classList.remove('hidden'); } else budgetBanner.classList.add('hidden');
  recentExpensesList.innerHTML=''; const sortedRecent=[...filtered].sort((a,b)=> new Date(b.date)-new Date(a.date)).slice(0,5);
  if(!sortedRecent.length) recentExpensesList.innerHTML='<li>No expenses to display.</li>';
  else sortedRecent.forEach(exp=>{ const li=document.createElement('li'); const mood=exp.mood? ` • <span>${moodLabel(exp.mood)}</span>`:''; li.innerHTML=`<div class="expense-item-info"><h4>${escapeHtml(exp.desc)} <span class="expense-category ${escapeHtml(exp.cat.split(' ')[0].toLowerCase())}">${escapeHtml(exp.cat)}</span></h4><p>${escapeHtml(exp.date)}${mood}</p></div><div class="expense-item-amount">₹${Number(exp.amount).toFixed(2)}</div>`; recentExpensesList.appendChild(li); });
  updateCharts(filtered);
}

function updateCharts(data){
  const trendCanvas=document.getElementById('spending-trend-chart'); const catCanvas=document.getElementById('categories-chart'); if(!trendCanvas||!catCanvas) return;
  const trendCtx=trendCanvas.getContext('2d'); if(spendingTrendChart) spendingTrendChart.destroy();
  const sorted=[...data].sort((a,b)=> new Date(a.date)-new Date(b.date)); const labels=sorted.map(e=>e.date); const values=sorted.map(e=>Number(e.amount||0));
  spendingTrendChart=new Chart(trendCtx,{ type:'line', data:{ labels: labels.length?labels:['No data'], datasets:[{ label:'Spending', data:values, borderColor:'#18BC9C', backgroundColor:'rgba(24,188,156,.1)', fill:true, tension:.4 }]}, options:{ responsive:true, maintainAspectRatio:false, scales:{ y:{ beginAtZero:true } } } });
  const catCtx=catCanvas.getContext('2d'); const categoryData=data.reduce((acc,e)=>{ acc[e.cat]=(acc[e.cat]||0)+Number(e.amount||0); return acc; },{});
  if(categoriesChart) categoriesChart.destroy();
  categoriesChart=new Chart(catCtx,{ type:'doughnut', data:{ labels:Object.keys(categoryData).length?Object.keys(categoryData):['No expenses'], datasets:[{ data:Object.keys(categoryData).length?Object.values(categoryData):[1], backgroundColor:['purple','orange','crimson','steelblue','mediumseagreen','darkgray'] }] }, options:{ responsive:true, maintainAspectRatio:false, plugins:{ legend:{ labels:{ usePointStyle:true, pointStyle:'circle', boxWidth:12, boxHeight:12 }, display:true, position:'top', align:'center' } } } });
}

function populateAllExpensesTable(filter = 'all'){
  allExpensesTbody.innerHTML=''; 
  let filteredExpenses = allExpenses;
  if(filter === 'personal') { filteredExpenses = allExpenses.filter(e => e.type === 'personal'); } else if (filter === 'organization') { filteredExpenses = allExpenses.filter(e => e.type === 'organization'); }
  const sorted=[...filteredExpenses].sort((a,b)=> new Date(b.date)-new Date(a.date)); 
  if(!sorted.length){ allExpensesTbody.innerHTML=`<tr><td colspan="10">No ${filter === 'all' ? '' : filter} expenses recorded.</td></tr>`; return; } 

  sorted.forEach((exp)=>{
    const photo = allBillPhotos.find(p => p.expenseId === exp.id); 

    let imageCellContent = '<span class="table-no-img">—</span>';
    if (exp.billPhoto) {
        imageCellContent = `
            <div class="table-img-icon-group">
                <i class="fas fa-image table-view-img-btn" data-id="${exp.id}" title="View Photo"></i>
                <i class="fas fa-pen table-edit-img-btn" data-id="${exp.id}" title="Edit Image"></i>
            </div>
        `;
    } else {
         imageCellContent = `
            <div class="table-img-icon-group">
                 <span class="table-no-img" style="margin-right: 4px;">—</span>
                <i class="fas fa-plus table-edit-img-btn" data-id="${exp.id}" title="Add Image"></i>
            </div>
        `;
    }

    const tr=document.createElement('tr');
    tr.innerHTML=`
      <td data-label="Date">${escapeHtml(exp.date)}</td>
      <td data-label="Description">${escapeHtml(exp.desc)}</td>
      <td data-label="Category"><span class="expense-category ${escapeHtml(exp.cat.split(' ')[0].toLowerCase())}">${escapeHtml(exp.cat)}</span></td>
      <td data-label="Amount">₹${Number(exp.amount).toFixed(2)}</td>
      <td data-label="Payment Method">${escapeHtml(exp.paymentMethod||'')}</td>
      <td data-label="Type">${escapeHtml(exp.type||'')}</td>
      <td data-label="Location">${escapeHtml(exp.location||'')}</td>
      <td data-label="Mood">${exp.mood? moodLabel(exp.mood):''}</td>
      <td data-label="Image">${imageCellContent}</td>
      <td data-label="Action">
        <button class="edit-action-btn" data-id="${exp.id}" title="Edit Expense"><i class="fas fa-pen-to-square"></i></button>
        <button class="delete-action-btn" data-id="${exp.id}" title="Delete"><i class="fas fa-trash"></i></button>
      </td>
    `;
    allExpensesTbody.appendChild(tr);
  });

  document.querySelectorAll('.table-view-img-btn').forEach(btn => {
      btn.addEventListener('click', function() {
          const id = parseFloat(this.dataset.id);
          const photo = allBillPhotos.find(p => p.expenseId === id);
          if (photo) showPhotoModal(photo.dataUrl);
      });
  });
  
  document.querySelectorAll('.table-edit-img-btn, .edit-action-btn').forEach(btn => {
    btn.addEventListener('click', function() {
        const id = parseFloat(this.dataset.id);
        showEditModal(id);
    });
  });

  document.querySelectorAll('.delete-action-btn').forEach(btn => {
    btn.addEventListener('click', function() {
      const id = parseInt(this.dataset.id);
      const expense = allExpenses.find(e => e.id === id);
      showDeleteModal(expense);
    });
  });
}

function updateTopBarActions(viewId) { const isDashboardOrAllExpenses = viewId === 'dashboard' || viewId === 'all-expenses'; filterControlsGroup.style.display = isDashboardOrAllExpenses ? 'flex' : 'none'; }
function openSidebarStatic(){ sidebar.classList.remove('open'); sidebar.setAttribute('aria-hidden','false'); }

// ==== Init ====
async function initializeApp(){
  // LOAD DATA FROM SERVER FIRST
  const dataLoaded = await loadData();

  if(!isMobile()) openSidebarStatic();
  
  switchView('home'); 
  updateHomeSummary();
  if(expenseDateInput) expenseDateInput.value = new Date().toISOString().split('T')[0];
  const now = new Date(); if(budgetMonthInput) budgetMonthInput.value = formatMonthLabel(now);
  if(incomeMonthInput) incomeMonthInput.value = formatMonthLabel(now); if(paymentDateInput) paymentDateInput.value = new Date().toISOString().split('T')[0];

  deleteModalClose.addEventListener('click', hideDeleteModal); deleteCancel.addEventListener('click', hideDeleteModal); deleteConfirm.addEventListener('click', handleDeleteExpense);
  paymentRepeatCheckbox.addEventListener('change', function() { if (this.checked) { repeatAfterGroup.classList.remove('hidden'); paymentRepeatDaysInput.disabled = false; paymentRepeatDaysInput.setAttribute('required', 'required'); paymentRepeatDaysInput.focus(); } else { repeatAfterGroup.classList.add('hidden'); paymentRepeatDaysInput.disabled = true; paymentRepeatDaysInput.removeAttribute('required'); paymentRepeatDaysInput.value = ''; } });
  photoModalClose.addEventListener('click', hidePhotoModal);
  
  // Income Listeners
  setIncomeBtn.addEventListener('click', () => showIncomeModal(true)); 
  incomeModalClose.addEventListener('click', hideIncomeModal); 
  incomeCancel.addEventListener('click', hideIncomeModal);
  incomeForm.addEventListener('submit', async (e) => { 
    e.preventDefault(); 
    const val = Number(incomeAmountInput.value); 
    if (!isFinite(val) || val < 0) { incomeAmountInput.focus(); incomeAmountInput.select(); return; } 
    
    const key = getCurrentMonthKey(); 
    const currentIncomes = { ...incomes, [key]: val };

    const success = await saveSetting('incomes', currentIncomes);
    
    if (success) {
        incomes = currentIncomes; // Update local state upon success
        updateHomeSummary(); 
        if (document.getElementById('dashboard-view').classList.contains('active')) { 
            const activeFilter = document.querySelector('.filter-btn.active')?.dataset.filter || 'all'; 
            populateDashboard(activeFilter); 
        } 
        hideIncomeModal();
    } else {
        alert("Failed to save income to the server.");
    }
  });

  // Payment Listeners
  if (addPaymentBtn) { // FIX for button initialization
      addPaymentBtn.addEventListener('click', showAddPaymentModal);
  }
  addPaymentModalClose.addEventListener('click', hideAddPaymentModal); 
  paymentCancel.addEventListener('click', hideAddPaymentModal); 
  addPaymentForm.addEventListener('submit', handleAddPayment);
  deletePaymentModalClose.addEventListener('click', hideDeletePaymentModal); 
  deletePaymentCancel.addEventListener('click', hideDeletePaymentModal); 
  deletePaymentConfirm.addEventListener('click', handlePaymentDeleteConfirm);
  
  // Budget Listeners
  setBudgetBtn.addEventListener('click', showBudgetModal); 
  budgetModalClose.addEventListener('click', hideBudgetModal); 
  budgetCancel.addEventListener('click', hideBudgetModal); 
  budgetForm.addEventListener('submit', async (e)=>{ 
    e.preventDefault(); 
    const val=Number(budgetAmountInput.value); 
    if(!isFinite(val)||val<0){ budgetAmountInput.focus(); budgetAmountInput.select(); return; } 
    
    const key=getCurrentMonthKey(); 
    const currentBudgets = { ...budgets, [key]: val };

    const success = await saveSetting('budgets', currentBudgets);

    if (success) {
        budgets = currentBudgets; // Update local state upon success
        updateHomeSummary(); 
        if(document.getElementById('dashboard-view').classList.contains('active')){ 
            const activeFilter=document.querySelector('.filter-btn.active')?.dataset.filter||'all'; 
            populateDashboard(activeFilter); 
        } 
        hideBudgetModal(); 
    } else {
        alert("Failed to save budget to the server.");
    }
  });

  // Edit Listeners
  editExpenseModalClose.addEventListener('click', hideEditModal); editExpenseCancel.addEventListener('click', hideEditModal); editExpenseForm.addEventListener('submit', handleEditExpenseSubmit);
  editDeletePhotoBtn.addEventListener('click', handleDeletePhotoInEditModal); editViewPhotoBtn.addEventListener('click', handleViewPhotoInEditModal); editBillPhotoPreview.addEventListener('click', handleViewPhotoInEditModal);
  editExpenseTypeSelector.querySelectorAll('.type-box').forEach(box => { box.addEventListener('click', function() { editExpenseTypeSelector.querySelectorAll('.type-box').forEach(b => b.classList.remove('selected')); this.classList.add('selected'); editExpenseTypeInput.value = this.dataset.type; }); });

  // Welcome / Rename Listeners (FIXED)
  if (userName === 'User') {
      showWelcomeModal(false);
  }
  renameBtn.addEventListener('click', () => { showWelcomeModal(true); });
  welcomeForm.addEventListener('submit', async function(e) { 
    e.preventDefault(); 
    const name = userNameInput.value.trim(); 
    if (name) { 
        const success = await saveSetting('userName', name); 
        
        if (success) {
            userName = name;
            updateUserNameDisplay(); 
            hideWelcomeModal(); 
            if (document.getElementById('home-view').classList.contains('active')) { dashboardSubtitle.textContent=`Welcome to Spendlens, ${userName}!`; } 
        } else {
            alert("Failed to save user name to the server.");
        }
    } 
  });

  // Home CTA listeners
  const homeCtaEmpty = document.getElementById('home-hero-empty');
  const homeCtaManage = document.getElementById('home-cta-manage');
  const homeCtaAdd = document.getElementById('home-cta-add');

  if (homeCtaEmpty) homeCtaEmpty.addEventListener('click', () => switchView('add-expense'));
  if (homeCtaManage) homeCtaManage.addEventListener('click', () => switchView('dashboard'));
  if (homeCtaAdd) homeCtaAdd.addEventListener('click', () => switchView('add-expense'));

  // Initial display update after load
  updateUserNameDisplay();
  
  // Sidebar and Nav Listeners
  collapseToggle.addEventListener('click', function(){ if(isMobile()) return; sidebar.classList.toggle('collapsed'); this.querySelector('i').classList.toggle('fa-angles-left'); this.querySelector('i').classList.toggle('fa-angles-right'); });
  window.addEventListener('resize', ()=>{ if(!isMobile()) { sidebar.classList.remove('collapsed'); openSidebarStatic(); } });
  document.querySelector('.sidebar-nav ul').addEventListener('click', function(e){ const link=e.target.closest('a[data-view]'); if(!link) return; e.preventDefault(); switchView(link.dataset.view); });
  mobileNav.addEventListener('click', function(e) {
      const link = e.target.closest('a[data-view]');
      if (!link) return;
      e.preventDefault();
      switchView(link.dataset.view);
  });
  document.querySelector('.right-actions').addEventListener('click', function(e){ const btn=e.target.closest('.filter-btn'); if(!btn) return; filterButtons.forEach(b=>b.classList.remove('active')); btn.classList.add('active'); const filter = btn.dataset.filter; const currentView = document.querySelector('.view.active').id; if(currentView === 'dashboard-view') { populateDashboard(filter); } else if(currentView === 'all-expenses-view') { populateAllExpensesTable(filter); } else { updateHomeSummary(); } });
  headerAddBtn.addEventListener('click', ()=> switchView('add-expense')); cancelBtn.addEventListener('click', ()=> switchView('home')); expenseTypeBoxes.forEach(box=>{ box.addEventListener('click', function(){ expenseTypeBoxes.forEach(b=>b.classList.remove('selected')); this.classList.add('selected'); expenseTypeInput.value=this.dataset.type; }); });


  // Add Expense Form Submit
  addExpenseForm.addEventListener('submit', async function(e){ 
      e.preventDefault(); 
      const monthKey = getCurrentMonthKey(); 
      if (getIncomeForMonth(monthKey) === null) { showIncomeModal(true); return; } 
      
      const files = billPhotoUploadInput.files; 
      const hasBillPhoto = files && files.length > 0;
      let photoDataUrl = null;

      if (hasBillPhoto) {
          photoDataUrl = await fileToDataUrl(files[0]);
      }
      
      const newExpenseData={ 
          date:document.getElementById('expense-date').value, 
          desc:document.getElementById('expense-desc').value, 
          cat:document.getElementById('expense-category').value, 
          amount:parseFloat(document.getElementById('expense-amount').value), 
          type:document.getElementById('expense-type').value, 
          paymentMethod:document.getElementById('payment-method').value, 
          location:document.getElementById('location').value, 
          mood:document.getElementById('mood').value, 
          billPhoto: hasBillPhoto ? 1 : 0, 
          photoDataUrl: photoDataUrl 
      }; 

      const result = await callApi('/api/expense', 'POST', newExpenseData);

      if (result && result.success) {
          // Reload all data from server to synchronize state
          const dataLoaded = await loadData();
          
          if (dataLoaded) {
              addExpenseForm.reset(); 
              billPhotoUploadInput.value = ''; 
              expenseTypeBoxes.forEach(b=>b.classList.remove('selected')); 
              document.querySelector('.type-box[data-type="personal"]').classList.add('selected'); 
              expenseTypeInput.value='personal'; 
              expenseDateInput.value=new Date().toISOString().split('T')[0]; 
              switchView('home'); 
              updateHomeSummary();
          }
      }
  }); 


  // Simplified Escape key listener
  document.addEventListener('keydown', (e)=>{ if(e.key==='Escape'){ if(welcomeModal.classList.contains('show')) hideWelcomeModal(); else if(budgetModal.classList.contains('show')) hideBudgetModal(); else if(incomeModal.classList.contains('show')) hideIncomeModal(); else if(addPaymentModal.classList.contains('show')) hideAddPaymentModal(); else if(deleteModal.classList.contains('show')) hideDeleteModal(); else if(deletePaymentModal.classList.contains('show')) hideDeletePaymentModal(); else if(photoModal.classList.contains('show')) hidePhotoModal(); else if(editExpenseModal.classList.contains('show')) hideEditModal(); } });
}

function escapeHtml(str){ return String(str).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'",'&#039;'); }

initializeApp();
"""

# --- Static File Routes ---

@app.route('/style.css')
def serve_css():
    """Serves the CSS content directly."""
    return Response(CSS_CONTENT, mimetype='text/css')

@app.route('/script.js')
def serve_js():
    """Serves the JavaScript content directly."""
    return Response(JS_CONTENT, mimetype='application/javascript')

@app.route('/manifest.json')
def serve_manifest():
    """Serves the manifest.json content directly."""
    MANIFEST_CONTENT = {
      "name": "SpendLens",
      "short_name": "SpendLens",
      "description": "Track and manage your expenses easily.",
      "start_url": "/",
      "display": "standalone",
      "background_color": "#ffffff",
      "theme_color": "#4CAF50",
      "icons": [
        { "src": "/logo.png", "sizes": "192x192", "type": "image/png" },
        { "src": "/logo.png", "sizes": "512x512", "type": "image/png" },
        { "src": "/logo.png", "sizes": "1024x1024", "type": "image/png", "purpose": "any maskable" }
      ]
    }
    return jsonify(MANIFEST_CONTENT)

@app.route('/service-worker.js')
def serve_service_worker():
    """Serves the service-worker.js content directly."""
    SW_CONTENT = """
self.addEventListener('install', e => {
  console.log('Service Worker installed');
});
self.addEventListener('fetch', () => {});
"""
    return Response(SW_CONTENT, mimetype='application/javascript')

@app.route('/logo.png')
def serve_logo():
    """
    NOTE: Serving a binary file (like a PNG) directly within a single Python file is highly impractical
    without converting it to Base64 first. 
    
    For simplicity in this single-file setup, I will instruct Flask to attempt to 
    send the file if it exists in the root folder, which violates the "no folders" rule 
    but is necessary for binary assets unless you want to paste the Base64 here. 
    
    **To truly adhere to the single folder rule, the user MUST put the 'logo.png' in 
    the same folder as 'run.py'.**
    """
    from flask import send_from_directory
    try:
        # Assuming logo.png is in the same directory as run.py
        return send_from_directory('.', 'logo.png', mimetype='image/png')
    except Exception as e:
        return f"Error serving logo.png: {e}", 404

# --- Main Route ---

@app.route('/')
def index():
    """Renders the main HTML template string."""
    # Use render_template_string to render the HTML string directly
    return render_template_string(INDEX_HTML)

# --- API Routes (Same as before) ---
# ... (API routes for /api/data, /api/expense, /api/payment, /api/settings are defined above)

# --- App Execution ---
if __name__ == '__main__':
    # Initialize DB only if it doesn't exist
    with app.app_context():
        try:
            get_db().execute("SELECT 1 FROM settings LIMIT 1")
        except sqlite3.OperationalError:
            init_db()
    
    app.run(debug=True)