import React, { useEffect, useState, useCallback } from 'react';
import { getReports, getReportDownloadUrl } from '../../services/api/workspace';

const ReportHistory = ({ investigationId, refreshTrigger }) => {
  const [reports, setReports] = useState([]);
  const [loading, setLoading] = useState(true);

  const fetchReports = useCallback(async () => {
    try {
      const data = await getReports(investigationId);
      setReports(data);
    } catch (err) {
      console.error("Failed to load report history:", err);
    } finally {
      setLoading(false);
    }
  }, [investigationId]);

  useEffect(() => {
    if (investigationId) {
      fetchReports();
    }
  }, [investigationId, fetchReports, refreshTrigger]);

  if (loading) return <div className="text-sm text-gray-500">Loading reports...</div>;
  if (!reports.length) return null;

  return (
    <div className="mt-6 border-t pt-4">
      <h3 className="font-medium text-gray-700 mb-3">Report History</h3>
      <ul className="space-y-2">
        {reports.map(r => (
          <li key={r.id} className="flex justify-between items-center text-sm p-2 bg-gray-50 rounded">
            <div>
              <span className="font-medium">{r.title}</span> — <span className="uppercase">{r.report_type}</span>
              <div className="text-xs text-gray-500">
                Generated: {new Date(r.created_at).toLocaleDateString()}
              </div>
            </div>
            {r.status === 'COMPLETED' ? (
              <a 
                href={getReportDownloadUrl(r.id)} 
                download
                className="text-indigo-600 hover:text-indigo-800"
              >
                Download
              </a>
            ) : r.status === 'FAILED' ? (
              <span className="text-red-500">Failed</span>
            ) : (
              <span className="text-orange-500">Generating...</span>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
};

export default ReportHistory;
