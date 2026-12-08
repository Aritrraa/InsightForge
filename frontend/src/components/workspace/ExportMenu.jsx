import React, { useState } from 'react';
import { generateReport } from '../../services/api/workspace';

const ExportMenu = ({ investigationId, onReportGenerated }) => {
  const [isOpen, setIsOpen] = useState(false);
  const [isGenerating, setIsGenerating] = useState(false);
  const [error, setError] = useState(null);

  const handleExport = async (format) => {
    setIsGenerating(true);
    setError(null);
    setIsOpen(false);
    
    try {
      await generateReport(investigationId, {
        format,
        title: "Investigation Report",
        include_charts: true,
        include_evidence_appendix: true
      });
      if (onReportGenerated) onReportGenerated();
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to generate report");
    } finally {
      setIsGenerating(false);
    }
  };

  return (
    <div className="relative">
      <button 
        onClick={() => setIsOpen(!isOpen)}
        disabled={isGenerating}
        className="px-4 py-2 bg-indigo-600 text-white rounded hover:bg-indigo-700 disabled:opacity-50"
      >
        {isGenerating ? 'Generating...' : 'Export'}
      </button>
      
      {isOpen && (
        <div className="absolute right-0 mt-2 w-48 bg-white border rounded shadow-lg z-50">
          <button 
            onClick={() => handleExport('pdf')}
            className="block w-full text-left px-4 py-2 hover:bg-gray-100"
          >
            PDF Report
          </button>
          <button 
            onClick={() => handleExport('excel')}
            className="block w-full text-left px-4 py-2 hover:bg-gray-100"
          >
            Excel Workbook
          </button>
          <button 
            onClick={() => handleExport('csv')}
            className="block w-full text-left px-4 py-2 hover:bg-gray-100"
          >
            CSV Data
          </button>
        </div>
      )}
      {error && <p className="text-red-500 text-sm mt-2 absolute right-0">{error}</p>}
    </div>
  );
};

export default ExportMenu;
