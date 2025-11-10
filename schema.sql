DROP TABLE IF EXISTS expenses;
DROP TABLE IF EXISTS payments;
DROP TABLE IF EXISTS settings;
DROP TABLE IF EXISTS photos;

-- Main expense tracking table
CREATE TABLE expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,
    desc TEXT NOT NULL,
    cat TEXT NOT NULL,
    amount REAL NOT NULL,
    type TEXT NOT NULL,
    paymentMethod TEXT,
    location TEXT,
    mood TEXT,
    billPhoto INTEGER NOT NULL -- 0 or 1
);

-- Upcoming payments/bills
CREATE TABLE payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    desc TEXT NOT NULL,
    amount REAL NOT NULL,
    date TEXT NOT NULL,
    isRepeating INTEGER NOT NULL,
    repeatDays INTEGER
);

-- User-specific settings (userName, budgets, incomes)
CREATE TABLE settings (
    key TEXT PRIMARY KEY,
    value TEXT
);

-- Bill photo data (Base64 data URL)
CREATE TABLE photos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    expenseId INTEGER NOT NULL UNIQUE,
    dataUrl TEXT NOT NULL,
    date TEXT,
    description TEXT,
    FOREIGN KEY (expenseId) REFERENCES expenses(id) ON DELETE CASCADE
);