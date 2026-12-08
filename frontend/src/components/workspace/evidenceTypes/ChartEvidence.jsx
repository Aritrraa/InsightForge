import React from 'react'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar, PieChart, Pie, Cell } from 'recharts'

const COLORS = ['#0B3D2E', '#C75B12', '#E6D5B8', '#1F1F1F', '#4A6D5E']

export default function ChartEvidence({ evidence }) {
  const { location_json: content, evidence_type } = evidence
  
  if (!content) return null

  // Minimal wrapper for Recharts based on type
  
  if (evidence_type === 'FORECAST_RESULT') {
    // Expect content to have historical and forecast data
    // Format could be [{ date, value, is_forecast }] or [{ date, historical_value, forecast_value }]
    const data = Array.isArray(content) ? content : (content.data || [])
    
    // Check if we have split keys
    const hasForecastKey = data.length > 0 && ('forecast_value' in data[0] || 'predicted' in data[0]);
    const fKey = data.length > 0 && 'predicted' in data[0] ? 'predicted' : 'forecast_value';
    const hKey = data.length > 0 && 'historical_value' in data[0] ? 'historical_value' : 'value';

    return (
      <div className="h-48 w-full bg-white p-2 border border-[#0B3D2E]/20">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data}>
            <CartesianGrid strokeDasharray="3 3" stroke="#eee" />
            <XAxis dataKey="date" tick={{fontSize: 9}} />
            <YAxis tick={{fontSize: 9}} />
            <Tooltip contentStyle={{fontSize: 10}} />
            {hasForecastKey ? (
              <>
                <Line type="monotone" dataKey={hKey} stroke="#0B3D2E" dot={false} strokeWidth={2} name="Historical" />
                <Line type="monotone" dataKey={fKey} stroke="#C75B12" strokeDasharray="5 5" dot={false} strokeWidth={2} name="Forecast" />
              </>
            ) : (
              <Line type="monotone" dataKey="value" stroke="#0B3D2E" dot={(props) => {
                if (props.payload.is_forecast) return <circle cx={props.cx} cy={props.cy} r={2} fill="#C75B12" />
                return null;
              }} strokeWidth={2} />
            )}
          </LineChart>
        </ResponsiveContainer>
      </div>
    )
  }

  if (evidence_type === 'ANOMALY_RESULT') {
    const data = Array.isArray(content) ? content : (content.data || [])
    
    // Custom dot for anomalies
    const renderDot = (props) => {
      const { cx, cy, payload } = props;
      if (payload.is_anomaly) {
        return (
          <circle cx={cx} cy={cy} r={4} stroke="red" strokeWidth={2} fill="white" />
        );
      }
      return null;
    };

    return (
      <div className="h-48 w-full bg-white p-2 border border-[#0B3D2E]/20">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data}>
            <CartesianGrid strokeDasharray="3 3" stroke="#eee" />
            <XAxis dataKey="date" tick={{fontSize: 9}} />
            <YAxis tick={{fontSize: 9}} />
            <Tooltip contentStyle={{fontSize: 10}} />
            <Line type="monotone" dataKey="value" stroke="#C75B12" dot={renderDot} activeDot={{ r: 4 }} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    )
  }

  if (evidence_type === 'SENTIMENT_RESULT') {
    let data = []
    if (Array.isArray(content)) {
      data = content
    } else {
      data.push({ name: 'Positive', value: content.positive || 0 })
      if (content.neutral !== undefined) data.push({ name: 'Neutral', value: content.neutral })
      data.push({ name: 'Negative', value: content.negative || 0 })
    }
    
    return (
      <div className="h-48 w-full bg-white p-2 border border-[#0B3D2E]/20">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={data}
              cx="50%"
              cy="50%"
              innerRadius={40}
              outerRadius={60}
              paddingAngle={5}
              dataKey="value"
            >
              {data.map((entry, index) => (
                <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
              ))}
            </Pie>
            <Tooltip contentStyle={{fontSize: 10}} />
          </PieChart>
        </ResponsiveContainer>
      </div>
    )
  }

  return <div className="text-xs italic text-gray-400">Chart not supported for this data</div>
}
