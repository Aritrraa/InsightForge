import React from 'react'

export default function SqlTableEvidence({ data }) {
  // data should have { columns: [], rows: [] } or just be an array of objects
  
  if (!data) return null
  
  let rows = []
  let columns = []
  
  if (Array.isArray(data)) {
    rows = data
    if (rows.length > 0) {
      columns = Object.keys(rows[0])
    }
  } else if (data.rows && data.columns) {
    rows = data.rows
    columns = data.columns
  } else if (data.data && Array.isArray(data.data)) {
    rows = data.data
    if (rows.length > 0) columns = Object.keys(rows[0])
  } else if (typeof data === 'string') {
    return <div className="text-xs font-mono bg-white p-2 border overflow-auto">{data}</div>
  }

  if (rows.length === 0) {
    return <div className="text-xs italic text-gray-500">No data</div>
  }

  // Cap rows for evidence panel display
  const displayRows = rows.slice(0, 10)
  const hasMore = rows.length > 10

  return (
    <div className="overflow-x-auto border border-[#0B3D2E]/20 bg-white">
      <table className="w-full text-left text-[10px] font-mono">
        <thead className="bg-[#FAF8F5] border-b border-[#0B3D2E]/20 text-[#0B3D2E]">
          <tr>
            {columns.map(col => (
              <th key={col} className="px-2 py-1 font-bold whitespace-nowrap">{col}</th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-[#0B3D2E]/10">
          {displayRows.map((row, i) => (
            <tr key={i} className="hover:bg-[#E6D5B8]/30">
              {columns.map(col => (
                <td key={col} className="px-2 py-1 whitespace-nowrap text-[#1F1F1F]">
                  {row[col] !== null && row[col] !== undefined ? String(row[col]) : ''}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {hasMore && (
        <div className="p-1 text-center bg-gray-50 text-[10px] text-gray-500 italic border-t">
          Showing 10 of {rows.length} rows
        </div>
      )}
    </div>
  )
}
