import React from 'react';
import { Link, useLocation } from 'react-router-dom';

const Sidebar = () => {
  const location = useLocation();

  const menuItems = [
    { path: '/', label: 'Dashboard', icon: '📊' },
    { path: '/upload', label: 'Upload Curriculum', icon: '📚' },
    { path: '/profile', label: 'Student Profile', icon: '👤' },
    { path: '/assessment', label: 'Assessment', icon: '📝' },
    { path: '/roadmap', label: 'Roadmap', icon: '🗺️' },
    { path: '/mentor', label: 'AI Mentor Chat', icon: '🤖' },
    { path: '/revision', label: 'Revision', icon: '🔄' },
    { path: '/interview', label: 'Interview', icon: '💼' },
    { path: '/projects', label: 'Project Recommendations', icon: '🚀' },
  ];

  return (
    <div className="w-64 bg-gray-900 min-h-screen text-white fixed left-0 top-0">
      <div className="p-6 border-b border-gray-700">
        <h1 className="text-xl font-bold">AI Study Companion</h1>
        <p className="text-gray-400 text-sm mt-1">Learning Platform</p>
      </div>
      <nav className="mt-6">
        {menuItems.map((item) => (
          <Link
            key={item.path}
            to={item.path}
            className={`flex items-center px-6 py-3 transition-colors ${
              location.pathname === item.path
                ? 'bg-blue-600 text-white'
                : 'text-gray-300 hover:bg-gray-800'
            }`}
          >
            <span className="mr-3 text-lg">{item.icon}</span>
            <span>{item.label}</span>
          </Link>
        ))}
      </nav>
    </div>
  );
};

export default Sidebar;
