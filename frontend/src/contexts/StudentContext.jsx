import React, { createContext, useContext, useState, useEffect } from 'react';

const StudentContext = createContext();

export const useStudent = () => {
  const context = useContext(StudentContext);
  if (!context) {
    throw new Error('useStudent must be used within a StudentProvider');
  }
  return context;
};

export const StudentProvider = ({ children }) => {
  const [studentId, setStudentId] = useState(() => {
    // Load from localStorage on initial render
    return localStorage.getItem('studentId') || null;
  });
  const [studentData, setStudentData] = useState(null);

  // Save studentId to localStorage whenever it changes
  useEffect(() => {
    if (studentId) {
      localStorage.setItem('studentId', studentId);
    } else {
      localStorage.removeItem('studentId');
    }
  }, [studentId]);

  const setStudent = (id, data = null) => {
    setStudentId(id);
    if (data) {
      setStudentData(data);
    }
  };

  const clearStudent = () => {
    setStudentId(null);
    setStudentData(null);
    localStorage.removeItem('studentId');
  };

  const value = {
    studentId,
    studentData,
    setStudent,
    clearStudent,
    hasStudent: !!studentId,
  };

  return (
    <StudentContext.Provider value={value}>
      {children}
    </StudentContext.Provider>
  );
};
