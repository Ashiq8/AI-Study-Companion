# AI Study Companion - Frontend

A complete React frontend for the AI Study Companion backend, featuring a modern, responsive interface for student learning management.

## Tech Stack

- **React 18** - UI Library
- **Vite** - Build Tool
- **React Router** - Navigation
- **Axios** - HTTP Client
- **Tailwind CSS** - Styling

## Prerequisites

- Node.js (v16 or higher)
- npm or yarn
- Backend server running on `http://127.0.0.1:8000`

## Installation

1. Navigate to the frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
```

## Running the Application

Start the development server:
```bash
npm run dev
```

The application will be available at `http://localhost:3000`

## Building for Production

Create an optimized production build:
```bash
npm run build
```

Preview the production build:
```bash
npm run preview
```

## Features

### Pages

1. **Dashboard** - Overview of student progress, completion rates, and next topics
2. **Upload Curriculum** - Upload and extract PDF curriculum files
3. **Student Profile** - Manage student information, preferences, and learning goals
4. **Assessment** - Take adaptive assessments, view results and mastery scores
5. **Roadmap** - Generate and manage personalized study roadmaps
6. **AI Mentor Chat** - Interactive Socratic mentoring with explanations and hints
7. **Revision** - Spaced repetition system for effective learning
8. **Interview** - AI-powered interview practice with adaptive difficulty
9. **Project Recommendations** - Get personalized project suggestions based on skills

### Key Features

- **Responsive Design** - Works on desktop and mobile devices
- **Real-time API Integration** - All features connect to the FastAPI backend
- **Loading States** - Visual feedback during API calls
- **Error Handling** - User-friendly error messages
- **Clean UI** - Modern interface with Tailwind CSS

## API Configuration

The frontend is configured to connect to the backend at `http://127.0.0.1:8000`. 

To change the API endpoint, edit `src/services/api.js`:

```javascript
const API_BASE_URL = 'http://127.0.0.1:8000';
```

## Default Student ID

The application uses `demo_student` as the default student ID. This can be changed in each page component by modifying the `studentId` state variable.

## Project Structure

```
frontend/
├── src/
│   ├── components/      # Reusable components (Sidebar, Navbar, Layout)
│   ├── pages/          # Page components
│   ├── services/       # API service layer
│   ├── App.jsx         # Main app with routing
│   ├── main.jsx        # Entry point
│   └── index.css       # Global styles
├── public/             # Static assets
├── index.html          # HTML template
├── package.json        # Dependencies
├── vite.config.js      # Vite configuration
├── tailwind.config.js  # Tailwind configuration
└── README.md           # This file
```

## Usage Workflow

1. **Start the Backend** - Ensure the FastAPI backend is running on port 8000
2. **Create Student Profile** - Go to Profile page and create a student account
3. **Upload Curriculum** - Upload a PDF curriculum on the Upload page
4. **Generate Roadmap** - Create a personalized study roadmap
5. **Take Assessments** - Test your knowledge with adaptive assessments
6. **Use AI Mentor** - Get help with difficult concepts
7. **Practice Interviews** - Improve your interview skills
8. **Complete Projects** - Work on recommended projects

## Troubleshooting

### Backend Connection Issues

If you see connection errors:
- Ensure the backend is running on `http://127.0.0.1:8000`
- Check that no firewall is blocking the connection
- Verify the backend API endpoints are accessible

### Build Errors

If you encounter build errors:
- Clear the node_modules folder and reinstall: `rm -rf node_modules && npm install`
- Clear the Vite cache: `rm -rf .vite`
- Ensure you're using Node.js v16 or higher

## Development

The application uses Vite for fast development with hot module replacement. Changes to components will automatically reflect in the browser.

## License

This frontend is part of the AI Study Companion project.
