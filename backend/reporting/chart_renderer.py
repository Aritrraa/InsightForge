import io
import matplotlib.pyplot as plt
from typing import Dict, Any, List

class ChartRenderer:
    @staticmethod
    def render_forecast(data: List[Dict[str, Any]]) -> bytes:
        plt.figure(figsize=(8, 4))
        dates = [d.get('date') for d in data]
        
        has_forecast_key = len(data) > 0 and ('forecast_value' in data[0] or 'predicted' in data[0])
        
        if has_forecast_key:
            f_key = 'predicted' if 'predicted' in data[0] else 'forecast_value'
            h_key = 'historical_value' if 'historical_value' in data[0] else 'value'
            
            h_vals = [d.get(h_key) for d in data]
            f_vals = [d.get(f_key) for d in data]
            
            plt.plot(dates, h_vals, label='Historical', color='#0B3D2E')
            plt.plot(dates, f_vals, label='Forecast', color='#C75B12', linestyle='--')
        else:
            vals = [d.get('value') for d in data]
            colors = ['#C75B12' if d.get('is_forecast') else '#0B3D2E' for d in data]
            plt.plot(dates, vals, color='#0B3D2E')
            for i, c in enumerate(colors):
                if c == '#C75B12':
                    plt.scatter(dates[i], vals[i], color=c, zorder=5)
                    
        plt.title('Forecast Analysis')
        plt.xlabel('Date')
        plt.ylabel('Value')
        plt.xticks(rotation=45, ha='right')
        plt.tight_layout()
        
        buf = io.BytesIO()
        plt.savefig(buf, format='png', dpi=100)
        plt.close()
        buf.seek(0)
        return buf.read()

    @staticmethod
    def render_anomaly(data: List[Dict[str, Any]]) -> bytes:
        plt.figure(figsize=(8, 4))
        dates = [d.get('date') for d in data]
        vals = [d.get('value') for d in data]
        
        plt.plot(dates, vals, color='#C75B12', zorder=1)
        
        a_dates = [d.get('date') for d in data if d.get('is_anomaly')]
        a_vals = [d.get('value') for d in data if d.get('is_anomaly')]
        
        plt.scatter(a_dates, a_vals, color='red', s=40, zorder=5, label='Anomaly')
        
        plt.title('Anomaly Detection')
        plt.xlabel('Date')
        plt.ylabel('Value')
        plt.xticks(rotation=45, ha='right')
        plt.legend()
        plt.tight_layout()
        
        buf = io.BytesIO()
        plt.savefig(buf, format='png', dpi=100)
        plt.close()
        buf.seek(0)
        return buf.read()

    @staticmethod
    def render_sentiment(content: Any) -> bytes:
        plt.figure(figsize=(6, 4))
        
        labels = []
        sizes = []
        colors = []
        
        if isinstance(content, list):
            for item in content:
                name = item.get('name')
                labels.append(name)
                sizes.append(item.get('value', 0))
                if name == 'Positive': colors.append('#0B3D2E')
                elif name == 'Negative': colors.append('#C75B12')
                else: colors.append('#E6D5B8')
        else:
            labels = ['Positive', 'Negative']
            sizes = [content.get('positive', 0), content.get('negative', 0)]
            colors = ['#0B3D2E', '#C75B12']
            if content.get('neutral') is not None:
                labels.insert(1, 'Neutral')
                sizes.insert(1, content.get('neutral'))
                colors.insert(1, '#E6D5B8')
                
        plt.pie(sizes, labels=labels, colors=colors, autopct='%1.1f%%', startangle=90)
        plt.axis('equal')
        plt.title('Sentiment Distribution')
        plt.tight_layout()
        
        buf = io.BytesIO()
        plt.savefig(buf, format='png', dpi=100)
        plt.close()
        buf.seek(0)
        return buf.read()
