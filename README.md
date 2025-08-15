# EduJagat - Educational Platform

A modern educational platform that enables teachers to upload PDF lessons and generate AI-enhanced content using Google's Gemini AI, making it more accessible and engaging for students.

## Features

- **Teacher Dashboard**: Upload PDFs, manage lesson content, and generate AI-enhanced materials
- **Student Portal**: Access enhanced content and view lesson materials
- **AI Integration**: Uses Google Gemini AI to transform lesson content based on teacher instructions
- **PDF Processing**: Extract and work with PDF content
- **Modern UI**: Built with React, TypeScript, and Tailwind CSS
- **Dockerized**: Complete containerization for easy deployment

## Architecture

- **Backend**: FastAPI (Python) with SQLite database
- **Frontend**: React with TypeScript and Vite
- **AI Service**: Google Gemini AI integration
- **Cache**: Redis (for future scalability)
- **Deployment**: Docker Compose

## Quick Start with Docker

### Prerequisites

- Docker and Docker Compose installed
- Google Gemini API key

### Setup

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd Prototype_01
   ```

2. **Configure environment variables**:
   The `.env` file is included in the repository with the API key:
   ```
   GEMINI_API_KEY=AIzaSyDpYs07m4DS09R7bdYbW1XL_OKay4yTsJI
   ```

3. **Start all services**:
   ```bash
   docker-compose up --build
   ```

4. **Access the application**:
   - Frontend: http://localhost (port 80)
   - Backend API: http://localhost:8000
   - Backend Health Check: http://localhost:8000/health

### Services

- **Backend**: Runs on port 8000
- **Frontend**: Runs on port 80 (nginx)
- **Redis**: Runs on port 6379

## Development Setup (Local)

### Backend

1. **Navigate to backend directory**:
   ```bash
   cd backend
   ```

2. **Create virtual environment**:
   ```bash
   python -m venv myenv
   source myenv/bin/activate  # On Windows: myenv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Run database migration**:
   ```bash
   python migrate_db.py
   ```

5. **Start backend server**:
   ```bash
   uvicorn main:app --reload --host 0.0.0.0 --port 8000
   ```

### Frontend

1. **Navigate to frontend directory**:
   ```bash
   cd project
   ```

2. **Install dependencies**:
   ```bash
   npm install
   ```

3. **Start development server**:
   ```bash
   npm run dev
   ```

## API Endpoints

### Core Endpoints
- `GET /` - Root endpoint
- `GET /health` - Health check
- `POST /select-user-type` - User type selection

### Lesson Content
- `POST /lesson-content/upload` - Upload PDF
- `GET /lesson-content/` - List all content
- `DELETE /lesson-content/{id}` - Delete content

### Educational Content (AI Enhanced)
- `POST /educational-content/generate` - Generate AI content
- `GET /educational-content/{id}` - Get specific content
- `GET /educational-content/` - List all enhanced content

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `GEMINI_API_KEY` | Google Gemini AI API key | Required |
| `DATABASE_URL` | Database connection string | `sqlite:///./assessment.db` |

## Docker Commands

### Build and Start
```bash
# Build and start all services
docker-compose up --build

# Start services in background
docker-compose up -d

# Start specific service
docker-compose up backend
```

### Management
```bash
# Stop all services
docker-compose down

# View logs
docker-compose logs

# View logs for specific service
docker-compose logs backend

# Restart service
docker-compose restart backend
```

### Cleanup
```bash
# Remove containers and networks
docker-compose down

# Remove containers, networks, and volumes
docker-compose down -v

# Remove images as well
docker-compose down --rmi all
```

## Project Structure

```
Prototype_01/
├── backend/                 # FastAPI backend
│   ├── routes/             # API routes
│   ├── services/           # Business logic (Gemini AI)
│   ├── models.py           # Database models
│   ├── main.py             # FastAPI app
│   ├── requirements.txt    # Python dependencies
│   └── Dockerfile          # Backend Docker config
├── project/                # React frontend
│   ├── src/                # Source code
│   ├── package.json        # Node dependencies
│   ├── Dockerfile          # Frontend Docker config
│   └── nginx.conf          # Nginx configuration
├── docker-compose.yml      # Multi-service orchestration
├── .env                    # Environment variables
└── README.md              # This file
```

## Usage Guide

### For Teachers

1. **Access the platform**: Go to http://localhost and select "Teacher"
2. **Upload PDFs**: Use the lesson content dashboard to upload PDF materials
3. **Generate Enhanced Content**: 
   - Select uploaded PDF
   - Choose specific text sections
   - Add instructional guidance
   - Generate AI-enhanced content using Gemini AI
4. **Manage Content**: View, edit, or delete generated content

### For Students

1. **Access the platform**: Go to http://localhost and select "Student"
2. **Browse Content**: View available enhanced content on the dashboard
3. **Study Materials**: Access AI-enhanced lesson content optimized for learning

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test with Docker Compose
5. Submit a pull request

## License

This project is licensed under the MIT License.

## Support

For issues and questions, please open a GitHub issue.
