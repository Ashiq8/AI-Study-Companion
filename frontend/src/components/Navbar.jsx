import React from 'react';

const Navbar = () => {
  return (
    <div className="fixed top-0 left-64 right-0 bg-white shadow-md h-16 z-10">
      <div className="h-full px-6 flex items-center justify-between">
        <div className="text-gray-600">
          <span className="font-medium">Welcome to AI Study Companion</span>
        </div>
        <div className="flex items-center space-x-4">
          <div className="text-sm text-gray-500">
            Student ID: <span className="font-medium text-gray-700">demo_student</span>
          </div>
          <div className="w-8 h-8 bg-blue-500 rounded-full flex items-center justify-center text-white font-medium">
            S
          </div>
        </div>
      </div>
    </div>
  );
};

export default Navbar;
