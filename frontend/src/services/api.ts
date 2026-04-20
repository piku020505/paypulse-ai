// Base API URL configuration
// In Vite, environment variables are prefixed with VITE_
const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

/**
 * Interface definitions for expected backend data structures
 */
export interface MetricsData {
  totalUsers: string;
  successRate: string;
  peakFailureHour: string;
  mostReliableApp: string;
  timeOfDay?: string;
  currentHour?: number;
  dailyActiveNow?: number;
  projectedTotal?: string;
  trends: {
    users: string;
    success: string;
    failure: string;
    reliability: string;
  }
}

export interface ChartData {
  trendData: Array<{ time: string, volume: number, failures: number }>;
  appData: Array<{ name: string, value: number, rate: number }>;
  failureData: Array<{ name: string, value: number }>;
  riskData: Array<{ id: string, app: string, failRate: string, status: string, lastTx: string }>;
}

export interface AppIntelligence {
  id: string;
  name: string;
  logoUrl: string;
  brandColor: string;
  specs: string[];
  drawbacks: string[];
}

export interface AnimatedReportData {
  failureDistribution: Array<{ app: string, serverTimeout: number, bankDecline: number, networkIssue: number }>;
  peakLoad: Array<{ hour: string, volume: number }>;
  reliabilityScores: Array<{ app: string, score: number }>;
  riskTiers: Array<{ name: string, value: number, color: string }>;
}

export interface HourlyTraffic {
  hour: string;
  hourNum: number;
  totalVolume: number;
  failures: number;
  failureRate: number;
  safetyLevel: 'safe' | 'moderate' | 'risky';
  appBreakdown: Record<string, { volume: number, failureRate: number, safetyLevel: string }>;
}

export interface TrafficSafetyData {
  hourlyTraffic: HourlyTraffic[];
  daySafety: Array<{ day: string, dayFull: string, failureRate: number, volume: number, safetyLevel: string }>;
  appSafetyScores: Array<{ app: string, safetyScore: number, overallFailureRate: number, bestHour: string, bestHourRate: number }>;
  safestWindows: string[];
  riskiestWindows: string[];
  summary: {
    safeHoursCount: number;
    moderateHoursCount: number;
    riskyHoursCount: number;
    bestTimeToTransact: string;
    worstTimeToTransact: string;
  };
  currentTime: {
    hour: number;
    minute: number;
    formatted: string;
    iso: string;
  };
}

/**
 * Helper to handle fetch responses and errors
 */
async function fetchWithRetry(url: string, options: RequestInit = {}) {
  try {
    const response = await fetch(`${API_BASE_URL}${url}`, {
      ...options,
      headers: {
        'Content-Type': 'application/json',
        ...options.headers,
      },
    });
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }
    
    return await response.json();
  } catch (error) {
    console.error(`API Error on ${url}:`, error);
    throw error;
  }
}

/**
 * Fetch high-level metrics for the Dashboard view
 */
export const fetchMetrics = async (days: number = 30): Promise<MetricsData> => {
  try {
    return await fetchWithRetry(`/metrics?days=${days}`);
  } catch (e) {
    console.warn("Backend not connected, falling back to mock metrics");
    const now = new Date();
    const hour = now.getHours();
    const timeOfDay = hour < 12 ? 'morning' : hour < 17 ? 'afternoon' : 'evening';
    // Scale users based on how far through the day we are
    const scaledUsers = Math.round(5240 * ((hour + 1) / 24));
    return {
      totalUsers: days === 1 ? scaledUsers.toLocaleString() : (days === 7 ? '3,668' : days === 15 ? '7,860' : '15,240'),
      successRate: "96.5%",
      peakFailureHour: "20:00",
      mostReliableApp: "GPay",
      timeOfDay,
      currentHour: hour,
      dailyActiveNow: Math.round(scaledUsers * 0.08),
      projectedTotal: '5,240',
      trends: { users: "+12.5%", success: "+1.2%", failure: "+180 fails", reliability: "98.2%" }
    };
  }
};

/**
 * Fetch detailed chart data for Analytics and Risk views
 */
export const fetchChartsData = async (days: number = 30): Promise<ChartData> => {
  try {
    return await fetchWithRetry(`/charts?days=${days}`);
  } catch (e) {
    console.warn("Backend not connected, falling back to mock chart data");
    // Fallback data
    return {
      trendData: [
        { time: '08:00', volume: 1200, failures: 12 },
        { time: '12:00', volume: 2800, failures: 45 },
        { time: '16:00', volume: 1900, failures: 22 },
        { time: '20:00', volume: 4500, failures: 180 },
        { time: '24:00', volume: 800, failures: 8 },
      ],
      appData: [
        { name: 'GPay', value: 4000, rate: 98.2 },
        { name: 'PhonePe', value: 3000, rate: 97.5 },
        { name: 'Paytm', value: 2000, rate: 95.1 },
      ],
      failureData: [
        { name: 'Network Timeout', value: 45 },
        { name: 'Insufficient Funds', value: 30 },
        { name: 'Bank Server Down', value: 15 },
        { name: 'Incorrect PIN', value: 10 },
      ],
      riskData: [
        { id: 'USR-891', app: 'GPay', failRate: '42%', status: 'Flagged', lastTx: '2 mins ago' },
        { id: 'USR-112', app: 'PhonePe', failRate: '38%', status: 'Investigating', lastTx: '15 mins ago' },
        { id: 'USR-994', app: 'Paytm', failRate: '65%', status: 'Blocked', lastTx: '1 hour ago' },
        { id: 'USR-228', app: 'GPay', failRate: '31%', status: 'Monitoring', lastTx: '3 hours ago' },
      ]
    };
  }
};

/**
 * Fetch specifications and drawbacks for each app
 */
export const fetchAppIntelligence = async (): Promise<AppIntelligence[]> => {
  try {
    return await fetchWithRetry('/app-intelligence');
  } catch (e) {
    console.warn("Backend not connected, falling back to mock intelligence");
    return [
      {
        id: "gpay", name: "Google Pay", logoUrl: "https://upload.wikimedia.org/wikipedia/commons/f/f2/Google_Pay_Logo.svg", brandColor: "#ea4335",
        specs: ["Multi-bank routing"], drawbacks: ["High latency on cross-border nodes."]
      }
    ];
  }
};

/**
 * Send a query to the Gemini AI backend
 */
export const sendChatbotQuery = async (message: string): Promise<{ reply: string }> => {
  try {
    return await fetchWithRetry('/chat', {
      method: 'POST',
      body: JSON.stringify({ message }),
    });
  } catch (e) {
    console.warn("Backend not connected, simulating AI response");
    // Fallback simulated response
    return new Promise(resolve => {
      setTimeout(() => {
        resolve({ reply: `[Mock API Response]: Received your query about "${message}". To get real data, ensure the Python FastAPI backend is running.` });
      }, 1500);
    });
  }
};

/**
 * Trigger Python backend to regenerate static Matplotlib reports
 */
export const generateReports = async (days: number = 30): Promise<{ success: boolean }> => {
  try {
    return await fetchWithRetry(`/generate-reports?days=${days}`);
  } catch (e) {
    console.warn("Backend not connected, simulating report generation");
    return new Promise(resolve => setTimeout(() => resolve({ success: true }), 2000));
  }
};

/**
 * Fetch highly formatted data specifically designed for the animated deep dive Recharts
 */
export const fetchAnimatedReports = async (days: number = 30): Promise<AnimatedReportData> => {
  try {
    return await fetchWithRetry(`/animated-reports?days=${days}`);
  } catch (e) {
    console.warn("Backend not connected, falling back to mock animated report data");
    return {
      failureDistribution: [
        { app: 'GPay', serverTimeout: 30, bankDecline: 50, networkIssue: 20 },
        { app: 'PhonePe', serverTimeout: 35, bankDecline: 40, networkIssue: 25 },
        { app: 'Paytm', serverTimeout: 25, bankDecline: 30, networkIssue: 45 }
      ],
      peakLoad: [
        { hour: '08:00', volume: 500 }, { hour: '12:00', volume: 800 },
        { hour: '16:00', volume: 1200 }, { hour: '20:00', volume: 2000 }
      ],
      reliabilityScores: [
        { app: 'GPay', score: 98.2 },
        { app: 'PhonePe', score: 97.5 },
        { app: 'Paytm', score: 95.1 }
      ],
      riskTiers: [
        { name: 'Low Risk', value: 75, color: '#10b981' },
        { name: 'Medium Risk', value: 15, color: '#f59e0b' },
        { name: 'High Risk', value: 10, color: '#ef4444' }
      ]
    };
  }
};

/**
 * Fetch traffic safety timeline data with hourly breakdown, day-of-week patterns,
 * per-app safety scores, and live time information
 */
export const fetchTrafficSafety = async (days: number = 30): Promise<TrafficSafetyData> => {
  try {
    return await fetchWithRetry(`/traffic-safety?days=${days}`);
  } catch (e) {
    console.warn("Backend not connected, falling back to mock traffic safety data");
    const now = new Date();
    // Generate realistic 24-hour mock data
    const hourlyPatterns: Record<number, { rate: number, vol: number }> = {
      0: { rate: 1.2, vol: 120 }, 1: { rate: 0.8, vol: 80 }, 2: { rate: 0.5, vol: 50 },
      3: { rate: 0.4, vol: 40 }, 4: { rate: 0.6, vol: 55 }, 5: { rate: 1.0, vol: 90 },
      6: { rate: 1.5, vol: 200 }, 7: { rate: 2.2, vol: 380 }, 8: { rate: 2.8, vol: 520 },
      9: { rate: 3.5, vol: 680 }, 10: { rate: 3.2, vol: 720 }, 11: { rate: 2.9, vol: 650 },
      12: { rate: 3.8, vol: 800 }, 13: { rate: 3.1, vol: 700 }, 14: { rate: 4.2, vol: 750 },
      15: { rate: 4.5, vol: 780 }, 16: { rate: 3.8, vol: 820 }, 17: { rate: 4.8, vol: 900 },
      18: { rate: 5.2, vol: 950 }, 19: { rate: 6.5, vol: 1100 }, 20: { rate: 7.2, vol: 1200 },
      21: { rate: 5.8, vol: 980 }, 22: { rate: 3.5, vol: 600 }, 23: { rate: 2.0, vol: 300 }
    };

    const classify = (rate: number) => rate < 3.0 ? 'safe' as const : rate < 5.5 ? 'moderate' as const : 'risky' as const;

    const hourlyTraffic: HourlyTraffic[] = Array.from({ length: 24 }, (_, h) => {
      const base = hourlyPatterns[h];
      const fails = Math.round(base.vol * base.rate / 100);
      return {
        hour: `${String(h).padStart(2, '0')}:00`,
        hourNum: h,
        totalVolume: base.vol,
        failures: fails,
        failureRate: base.rate,
        safetyLevel: classify(base.rate),
        appBreakdown: {
          'GPay': { volume: Math.round(base.vol * 0.4), failureRate: +(base.rate * 0.7).toFixed(2), safetyLevel: classify(base.rate * 0.7) },
          'PhonePe': { volume: Math.round(base.vol * 0.35), failureRate: +(base.rate * 0.9).toFixed(2), safetyLevel: classify(base.rate * 0.9) },
          'Paytm': { volume: Math.round(base.vol * 0.25), failureRate: +(base.rate * 1.4).toFixed(2), safetyLevel: classify(base.rate * 1.4) }
        }
      };
    });

    return {
      hourlyTraffic,
      daySafety: [
        { day: 'Mon', dayFull: 'Monday', failureRate: 3.2, volume: 12000, safetyLevel: 'moderate' },
        { day: 'Tue', dayFull: 'Tuesday', failureRate: 2.8, volume: 11500, safetyLevel: 'safe' },
        { day: 'Wed', dayFull: 'Wednesday', failureRate: 2.5, volume: 11000, safetyLevel: 'safe' },
        { day: 'Thu', dayFull: 'Thursday', failureRate: 3.1, volume: 12200, safetyLevel: 'moderate' },
        { day: 'Fri', dayFull: 'Friday', failureRate: 4.5, volume: 14000, safetyLevel: 'moderate' },
        { day: 'Sat', dayFull: 'Saturday', failureRate: 5.8, volume: 15000, safetyLevel: 'risky' },
        { day: 'Sun', dayFull: 'Sunday', failureRate: 4.2, volume: 13000, safetyLevel: 'moderate' }
      ],
      appSafetyScores: [
        { app: 'GPay', safetyScore: 97.5, overallFailureRate: 2.5, bestHour: '03:00', bestHourRate: 0.28 },
        { app: 'PhonePe', safetyScore: 96.5, overallFailureRate: 3.5, bestHour: '03:00', bestHourRate: 0.36 },
        { app: 'Paytm', safetyScore: 94.5, overallFailureRate: 5.5, bestHour: '02:00', bestHourRate: 0.7 }
      ],
      safestWindows: ['00:00 - 06:59', '22:00 - 23:59'],
      riskiestWindows: ['19:00 - 21:59'],
      summary: {
        safeHoursCount: 10,
        moderateHoursCount: 9,
        riskyHoursCount: 5,
        bestTimeToTransact: '00:00 - 06:59',
        worstTimeToTransact: '19:00 - 21:59'
      },
      currentTime: {
        hour: now.getHours(),
        minute: now.getMinutes(),
        formatted: now.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit', hour12: true }),
        iso: now.toISOString()
      }
    };
  }
};
