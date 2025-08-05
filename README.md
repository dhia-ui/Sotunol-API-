# Sotunol API

A FastAPI-based backend application for managing financial transactions including Cheques, Kimbiales, and POS systems.

## 🚀 Features

- **Cheque Management**: Create, read, update, and delete cheque records
- **Kimbiale Management**: Handle kimbiale transactions and records
- **POS Management**: Manage Point of Sale transactions
- **RESTful API**: Clean and intuitive API endpoints
- **Database Integration**: SQLAlchemy ORM with PostgreSQL support
- **Auto-generated Documentation**: Interactive Swagger UI and ReDoc

## 🛠️ Tech Stack

- **Framework**: FastAPI
- **Database**: PostgreSQL with SQLAlchemy ORM
- **Authentication**: JWT tokens with python-jose
- **Password Hashing**: bcrypt with passlib
- **API Documentation**: Swagger UI / OpenAPI
- **Testing**: pytest with coverage

## 📋 Prerequisites

- Python 3.8+
- PostgreSQL database
- pip (Python package manager)

## 🚀 Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/dhia-ui/Sotunol-API-.git
   cd Sotunol-API-
   ```

2. **Create and activate virtual environment**
   ```bash
   python -m venv venv
   # On Windows
   venv\Scripts\activate
   # On macOS/Linux
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   Create a `.env` file in the root directory:
   ```env
   DATABASE_URL=postgresql://username:password@localhost:5432/sotunol_db
   SECRET_KEY=your-secret-key-here
   ALGORITHM=HS256
   ACCESS_TOKEN_EXPIRE_MINUTES=30
   ```

5. **Run database migrations**
   ```bash
   python migrate.py
   ```

## 🏃‍♂️ Running the Application

Start the development server:

```bash
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at:
- **API Base URL**: http://localhost:8000
- **Interactive Documentation**: http://localhost:8000/docs
- **Alternative Documentation**: http://localhost:8000/redoc

## 📚 API Endpoints

### Root
- `GET /` - Welcome message and API status

### Cheque Endpoints
- `GET /cheques/` - List all cheques
- `POST /cheques/` - Create a new cheque
- `GET /cheques/{cheque_id}` - Get specific cheque
- `PUT /cheques/{cheque_id}` - Update cheque
- `DELETE /cheques/{cheque_id}` - Delete cheque

### Kimbiale Endpoints
- `GET /kimbiales/` - List all kimbiales
- `POST /kimbiales/` - Create a new kimbiale
- `GET /kimbiales/{kimbiale_id}` - Get specific kimbiale
- `PUT /kimbiales/{kimbiale_id}` - Update kimbiale
- `DELETE /kimbiales/{kimbiale_id}` - Delete kimbiale

### POS Endpoints
- `GET /pos/` - List all POS transactions
- `POST /pos/` - Create a new POS transaction
- `GET /pos/{pos_id}` - Get specific POS transaction
- `PUT /pos/{pos_id}` - Update POS transaction
- `DELETE /pos/{pos_id}` - Delete POS transaction

## 🧪 Testing

Run the test suite:

```bash
pytest
```

Run tests with coverage:

```bash
pytest --cov=.
```

## 📁 Project Structure

```
Backend sotunol/
├── db/                    # Database configuration
│   ├── base.py
│   ├── session.py
│   └── ...
├── endpoints/             # API endpoints
│   ├── cheque.py
│   ├── kimbiale.py
│   └── pos.py
├── models/               # SQLAlchemy models
│   ├── cheque.py
│   ├── kimbiale.py
│   └── pos.py
├── schemas/              # Pydantic schemas
│   ├── cheque.py
│   ├── kimbiale.py
│   └── pos.py
├── repository/           # Data access layer
│   ├── cheque.py
│   ├── kimbiale.py
│   └── pos.py
├── exceptions/           # Custom exception handlers
├── main.py              # FastAPI application entry point
├── requirements.txt      # Python dependencies
└── README.md           # This file
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 👨‍💻 Author

**Dhia** - [GitHub Profile](https://github.com/dhia-ui)

## 🙏 Acknowledgments

- FastAPI team for the amazing framework
- SQLAlchemy for the ORM
- All contributors and supporters

---

⭐ If you find this project helpful, please give it a star!
