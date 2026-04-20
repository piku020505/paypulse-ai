import { useState, useRef, useEffect } from 'react';
import { 
  LayoutDashboard, 
  LineChart, 
  AlertTriangle, 
  MessageSquare, 
  Settings, 
  Bell, 
  Search,
  Activity,
  User,
  LogOut,
  ChevronDown,
  Bot,
  Send,
  ArrowUpRight,
  Server,
  BarChart2,
  Loader2,
  Clock,
  Shield,
  ShieldCheck,
  ShieldAlert,
  Zap
} from 'lucide-react';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip as RechartsTooltip, ResponsiveContainer, BarChart, Bar, PieChart, Pie, Cell, Legend, ReferenceLine, ComposedChart, Line } from 'recharts';
import { motion, AnimatePresence } from 'framer-motion';
import { fetchMetrics, fetchChartsData, sendChatbotQuery, fetchAppIntelligence, fetchAnimatedReports, fetchTrafficSafety, MetricsData, ChartData, AppIntelligence, AnimatedReportData, TrafficSafetyData } from '../services/api';

const COLORS = ['#3b82f6', '#8b5cf6', '#ef4444', '#f59e0b'];

/** Lightweight markdown → HTML converter for chat messages */
function renderMarkdown(text: string): string {
  let html = text
    // Escape HTML entities first
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    // Headers
    .replace(/^### (.+)$/gm, '<h3 class="chat-h3">$1</h3>')
    .replace(/^## (.+)$/gm, '<h2 class="chat-h2">$1</h2>')
    // Bold & italic
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.+?)\*/g, '<em>$1</em>')
    // Blockquotes
    .replace(/^&gt; (.+)$/gm, '<blockquote class="chat-quote">$1</blockquote>')
    // Bullet lists
    .replace(/^- (.+)$/gm, '<li class="chat-li">$1</li>')
    // Inline code
    .replace(/`([^`]+)`/g, '<code class="chat-code">$1</code>')
    // Horizontal rules
    .replace(/^---$/gm, '<hr class="chat-hr" />');

  // Wrap consecutive <li> in <ul>
  html = html.replace(/((?:<li class="chat-li">.*<\/li>\n?)+)/g, '<ul class="chat-ul">$1</ul>');

  // Tables: detect | header | rows
  const lines = html.split('\n');
  const out: string[] = [];
  let inTable = false;
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i].trim();
    if (line.startsWith('|') && line.endsWith('|')) {
      const cells = line.split('|').filter(c => c.trim() !== '');
      // Skip separator rows like |---|---|---|
      if (cells.every(c => /^[\s-:]+$/.test(c))) continue;
      if (!inTable) {
        out.push('<table class="chat-table"><thead><tr>');
        cells.forEach(c => out.push(`<th>${c.trim()}</th>`));
        out.push('</tr></thead><tbody>');
        inTable = true;
      } else {
        out.push('<tr>');
        cells.forEach(c => out.push(`<td>${c.trim()}</td>`));
        out.push('</tr>');
      }
    } else {
      if (inTable) { out.push('</tbody></table>'); inTable = false; }
      out.push(line);
    }
  }
  if (inTable) out.push('</tbody></table>');
  html = out.join('\n');

  // Paragraphs: wrap remaining loose text blocks
  html = html
    .split('\n\n')
    .map(block => {
      // Don't wrap blocks that already start with HTML tags like <table>, <h3>, <ul>
      if (block.trim().startsWith('<')) return block;
      return '<p class="chat-p">' + block.replace(/\n/g, '<br />') + '</p>';
    })
    .join('\n');

  return html;
}

const DashboardPage = () => {
  const [activeTab, setActiveTab] = useState('dashboard');
  const [isProfileOpen, setIsProfileOpen] = useState(false);
  const [isNotificationsOpen, setIsNotificationsOpen] = useState(false);
  const [timeRange, setTimeRange] = useState(30);
  
  // Data State
  const [metrics, setMetrics] = useState<MetricsData | null>(null);
  const [chartsData, setChartsData] = useState<ChartData | null>(null);
  const [appIntel, setAppIntel] = useState<AppIntelligence[] | null>(null);
  
  // Reports State
  const [animatedReports, setAnimatedReports] = useState<AnimatedReportData | null>(null);
  
  // Traffic Safety State
  const [trafficSafety, setTrafficSafety] = useState<TrafficSafetyData | null>(null);
  const [liveTime, setLiveTime] = useState(new Date());
  const [animatedHourIndex, setAnimatedHourIndex] = useState(0);
  const [isAutoAnimating, setIsAutoAnimating] = useState(true);
  
  // Chat State
  const [chatInput, setChatInput] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const [messages, setMessages] = useState([
    { role: 'assistant', content: '👋 Welcome! I am your PayPulse AI data analyst. How can I help you analyze the transaction data today?' }
  ]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isTyping]);

  // Fetch initial data on mount and when timeRange changes
  useEffect(() => {
    const loadData = async () => {
      // Clear data to trigger loading feel (optional, but good for UI responsiveness)
      setMetrics(null); 
      setChartsData(null);
      
      const [metricsRes, chartsRes, intelRes, animatedRes, safetyRes] = await Promise.all([
        fetchMetrics(timeRange),
        fetchChartsData(timeRange),
        fetchAppIntelligence(),
        fetchAnimatedReports(timeRange),
        fetchTrafficSafety(timeRange)
      ]);
      
      setMetrics(metricsRes);
      setChartsData(chartsRes);
      setAppIntel(intelRes);
      setAnimatedReports(animatedRes);
      setTrafficSafety(safetyRes);
    };
    loadData();
  }, [timeRange]);

  // Live clock tick - updates every second
  useEffect(() => {
    const clockInterval = setInterval(() => setLiveTime(new Date()), 1000);
    return () => clearInterval(clockInterval);
  }, []);

  // Auto-animate through hours when on traffic safety tab
  useEffect(() => {
    if (activeTab !== 'safety' || !isAutoAnimating || !trafficSafety) return;
    const animInterval = setInterval(() => {
      setAnimatedHourIndex(prev => (prev + 1) % 24);
    }, 1200);
    return () => clearInterval(animInterval);
  }, [activeTab, isAutoAnimating, trafficSafety]);

  const suggestedQueries = [
    "Which app is best?",
    "Why do transactions fail?",
    "Show peak hours"
  ];

  const handleSuggestedQuery = (query: string) => {
    setChatInput(query);
  };

  const handleSendMessage = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!chatInput.trim()) return;
    
    const userMessage = chatInput;
    setMessages(prev => [...prev, { role: 'user', content: userMessage }]);
    setChatInput('');
    setIsTyping(true);
    
    // Call the API
    const response = await sendChatbotQuery(userMessage);
    
    setIsTyping(false);
    setMessages(prev => [...prev, { 
      role: 'assistant', 
      content: response.reply 
    }]);
  };

  return (
    <div className="flex h-screen bg-[#F8FAFC] font-sans text-slate-900 overflow-hidden">
      
      {/* Sidebar */}
      <aside className="w-64 bg-white border-r border-slate-200 flex flex-col hidden md:flex z-20">
        <div className="h-16 flex items-center px-6 border-b border-slate-100">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 bg-primary-600 rounded-lg flex items-center justify-center shadow-md shadow-primary-500/20">
              <Activity className="text-white w-5 h-5" />
            </div>
            <span className="text-lg font-bold tracking-tight">PayPulse AI</span>
          </div>
        </div>
        
        <div className="flex-1 py-6 px-4 flex flex-col gap-1 overflow-y-auto">
          <SidebarItem icon={<LayoutDashboard size={20} />} label="Dashboard" active={activeTab === 'dashboard'} onClick={() => setActiveTab('dashboard')} />
          <SidebarItem icon={<LineChart size={20} />} label="Analytics" active={activeTab === 'analytics'} onClick={() => setActiveTab('analytics')} />
          <SidebarItem icon={<AlertTriangle size={20} />} label="Risk Center" active={activeTab === 'risk'} onClick={() => setActiveTab('risk')} />
          <SidebarItem icon={<Server size={20} />} label="App Intelligence" active={activeTab === 'intelligence'} onClick={() => setActiveTab('intelligence')} />
          <SidebarItem icon={<BarChart2 size={20} />} label="Deep Dive Reports" active={activeTab === 'reports'} onClick={() => setActiveTab('reports')} />
          <SidebarItem icon={<Shield size={20} />} label="Traffic Safety" active={activeTab === 'safety'} onClick={() => setActiveTab('safety')} />
          
          <div className="mt-8 mb-2 px-3 text-xs font-semibold text-slate-400 uppercase tracking-wider">AI Assistant</div>
          <SidebarItem icon={<MessageSquare size={20} />} label="Gemini Chat" active={activeTab === 'chat'} onClick={() => setActiveTab('chat')} />
        </div>
        
        <div className="p-4 border-t border-slate-100">
          <SidebarItem icon={<Settings size={20} />} label="Settings" active={false} onClick={() => {}} />
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 flex flex-col relative overflow-hidden">
        
        {/* Animated Gradient Background specific to Dashboard */}
        <div className="absolute inset-0 z-0 overflow-hidden pointer-events-none opacity-50">
          <div className="absolute top-[-20%] right-[-10%] w-[50%] h-[50%] rounded-full bg-blue-100/50 blur-[120px]"></div>
          <div className="absolute bottom-[-10%] left-[-10%] w-[40%] h-[40%] rounded-full bg-indigo-50/60 blur-[100px]"></div>
        </div>

        {/* Top Navbar */}
        <header className="h-16 bg-white/70 backdrop-blur-md border-b border-slate-200 flex items-center justify-between px-6 z-10 sticky top-0">
          <div className="flex items-center bg-slate-100 px-3 py-1.5 rounded-lg border border-slate-200 w-64 focus-within:ring-2 focus-within:ring-primary-500/50 focus-within:border-primary-500 transition-all">
            <Search className="text-slate-400 w-4 h-4 mr-2" />
            <input type="text" placeholder="Search insights..." className="bg-transparent border-none outline-none text-sm w-full placeholder:text-slate-400" />
          </div>
          
          <div className="flex items-center gap-4 relative">
            <button 
              onClick={() => {
                setIsNotificationsOpen(!isNotificationsOpen);
                setIsProfileOpen(false);
              }}
              className="relative p-2 text-slate-400 hover:text-slate-600 transition-colors"
            >
              <Bell size={20} />
              <span className="absolute top-1 right-1 w-2 h-2 bg-red-500 rounded-full border border-white"></span>
            </button>
            
            {/* Notifications Dropdown */}
            {isNotificationsOpen && (
              <div className="absolute top-12 right-12 w-80 bg-white border border-slate-100 rounded-xl shadow-xl shadow-slate-200/50 py-2 z-50">
                <div className="px-4 py-2 border-b border-slate-50 font-bold text-slate-800 text-sm">Notifications</div>
                <div className="p-4 text-sm text-slate-500 hover:bg-slate-50 cursor-pointer">
                  <p className="font-semibold text-slate-800">High Failure Rate Detected</p>
                  <p className="text-xs mt-1">Paytm nodes are experiencing 15% failure rate.</p>
                </div>
                <div className="p-4 text-sm text-slate-500 hover:bg-slate-50 cursor-pointer border-t border-slate-50">
                  <p className="font-semibold text-slate-800">Server Peak Started</p>
                  <p className="text-xs mt-1">Transaction volume exceeded 5,000 req/sec.</p>
                </div>
              </div>
            )}

            <div 
              onClick={() => {
                setIsProfileOpen(!isProfileOpen);
                setIsNotificationsOpen(false);
              }}
              className="flex items-center gap-2 cursor-pointer group"
            >
              <div className="w-8 h-8 rounded-full bg-gradient-to-tr from-primary-500 to-indigo-600 flex items-center justify-center text-white text-sm font-bold shadow-md group-hover:shadow-lg transition-all">
                AD
              </div>
              <ChevronDown size={14} className="text-slate-400 group-hover:text-slate-600 transition-colors" />
            </div>

            {/* Profile Dropdown */}
            {isProfileOpen && (
              <div className="absolute top-12 right-0 w-48 bg-white border border-slate-100 rounded-xl shadow-xl shadow-slate-200/50 py-2 z-50">
                <div className="px-4 py-3 border-b border-slate-50">
                  <p className="text-sm font-bold text-slate-800">Alex Doe</p>
                  <p className="text-xs text-slate-500">alex@upi-insight.ai</p>
                </div>
                <button className="w-full text-left px-4 py-2 text-sm text-slate-600 hover:bg-slate-50 hover:text-slate-900 flex items-center gap-2 mt-1">
                  <User size={14} /> Profile Settings
                </button>
                <button className="w-full text-left px-4 py-2 text-sm text-red-600 hover:bg-red-50 flex items-center gap-2">
                  <LogOut size={14} /> Sign Out
                </button>
              </div>
            )}
          </div>
        </header>

        {/* Scrollable Content */}
        <div className="flex-1 overflow-y-auto p-6 md:p-8 z-10">
          
          <div className="max-w-6xl mx-auto space-y-6">
            <motion.div 
              initial={{ opacity: 0, y: -10 }}
              animate={{ opacity: 1, y: 0 }}
              className="flex justify-between items-end mb-8"
            >
              <div>
                <h1 className="text-2xl font-bold text-slate-900">
                  {activeTab === 'dashboard' && `Good ${metrics?.timeOfDay || 'morning'}, Alex 👋`}
                  {activeTab === 'analytics' && 'Analytics Overview'}
                  {activeTab === 'risk' && 'Risk Analysis Center'}
                  {activeTab === 'intelligence' && 'App Intelligence'}
                  {activeTab === 'reports' && 'Deep Dive Python Reports'}
                  {activeTab === 'safety' && 'Traffic Safety Timeline'}
                  {activeTab === 'chat' && 'AI Data Assistant'}
                </h1>
                <p className="text-sm text-slate-500 mt-1">
                  {activeTab === 'dashboard' && (timeRange === 1
                    ? `Live tracking · ${(metrics?.dailyActiveNow ?? 0).toLocaleString()} users active this hour`
                    : "Here's what's happening with your UPI infrastructure today."
                  )}
                  {activeTab === 'intelligence' && "Deep technical breakdown of merchant infrastructure."}
                  {activeTab === 'reports' && "Deep technical interactive graphical breakdowns dynamically generated by Python."}
                  {activeTab === 'safety' && "Real-time traffic analysis — know when it's safest to transact."}
                  {(activeTab !== 'dashboard' && activeTab !== 'intelligence' && activeTab !== 'reports' && activeTab !== 'safety') && "Real-time metrics and deep insights."}
                </p>
              </div>
              
              <div className="bg-white border border-slate-200 rounded-lg p-1 flex shadow-sm">
                <button 
                  onClick={() => setTimeRange(1)}
                  className={`px-4 py-1.5 text-sm font-medium rounded-md transition-colors ${timeRange === 1 ? 'bg-slate-100 text-slate-800' : 'text-slate-500 hover:text-slate-800'}`}
                >
                  Today
                </button>
                <button 
                  onClick={() => setTimeRange(7)}
                  className={`px-4 py-1.5 text-sm font-medium rounded-md transition-colors ${timeRange === 7 ? 'bg-slate-100 text-slate-800' : 'text-slate-500 hover:text-slate-800'}`}
                >
                  7D
                </button>
                <button 
                  onClick={() => setTimeRange(15)}
                  className={`px-4 py-1.5 text-sm font-medium rounded-md transition-colors ${timeRange === 15 ? 'bg-slate-100 text-slate-800' : 'text-slate-500 hover:text-slate-800'}`}
                >
                  15D
                </button>
                <button 
                  onClick={() => setTimeRange(30)}
                  className={`px-4 py-1.5 text-sm font-medium rounded-md transition-colors ${timeRange === 30 ? 'bg-slate-100 text-slate-800' : 'text-slate-500 hover:text-slate-800'}`}
                >
                  30D
                </button>
              </div>
            </motion.div>

            {/* Metrics Row */}
            <motion.div 
              initial="hidden"
              animate="visible"
              variants={{
                visible: { transition: { staggerChildren: 0.1 } }
              }}
              className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6"
            >
              <MetricCard title="Total Users" value={metrics?.totalUsers || "-"} trend={metrics?.trends.users || "-"} />
              <MetricCard title="Success Rate" value={metrics?.successRate || "-"} trend={metrics?.trends.success || "-"} isGood={true} />
              <MetricCard title="Peak Failure Hour" value={metrics?.peakFailureHour || "-"} trend={metrics?.trends.failure || "-"} isGood={false} />
              <MetricCard title="Most Reliable App" value={metrics?.mostReliableApp || "-"} trend={metrics?.trends.reliability || "-"} />
            </motion.div>

            {/* Main Content Area based on Tab */}
            <AnimatePresence mode="wait">
              {activeTab === 'dashboard' && (
                <motion.div 
                  key="dashboard-view"
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -20 }}
                  transition={{ duration: 0.4 }}
                  className="mt-8 space-y-6"
                >
                  {/* Live Activity Banner - shown in Today mode */}
                  {timeRange === 1 && metrics && (
                    <motion.div
                      initial={{ opacity: 0, scale: 0.95 }}
                      animate={{ opacity: 1, scale: 1 }}
                      className="glass-card p-6 bg-gradient-to-r from-indigo-50 via-blue-50 to-violet-50 border-indigo-100 rounded-3xl"
                    >
                      <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
                        <div className="flex items-center gap-4">
                          <div className="relative">
                            <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-primary-500 to-indigo-600 flex items-center justify-center shadow-lg shadow-indigo-500/20">
                              <Activity className="w-7 h-7 text-white" />
                            </div>
                            <motion.div
                              className="absolute -top-1 -right-1 w-4 h-4 bg-emerald-400 rounded-full border-2 border-white"
                              animate={{ scale: [1, 1.3, 1], opacity: [1, 0.7, 1] }}
                              transition={{ duration: 2, repeat: Infinity }}
                            />
                          </div>
                          <div>
                            <div className="text-sm font-bold text-indigo-600 uppercase tracking-wider">Live Today</div>
                            <div className="text-2xl font-black text-slate-900 tracking-tight font-mono">
                              {liveTime.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: true })}
                            </div>
                          </div>
                        </div>
                        <div className="flex gap-6 flex-wrap">
                          <div className="text-center">
                            <div className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">Active This Hour</div>
                            <div className="text-2xl font-black text-primary-600">{(metrics.dailyActiveNow ?? 0).toLocaleString()}</div>
                          </div>
                          <div className="text-center border-l border-indigo-200 pl-6">
                            <div className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">Today So Far</div>
                            <div className="text-2xl font-black text-slate-900">{metrics.totalUsers}</div>
                          </div>
                          <div className="text-center border-l border-indigo-200 pl-6">
                            <div className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">Projected Total</div>
                            <div className="text-2xl font-black text-indigo-600">{metrics.projectedTotal || '-'}</div>
                          </div>
                        </div>
                      </div>
                      <div className="mt-5">
                        <div className="flex justify-between text-xs font-semibold text-slate-500 mb-1.5">
                          <span>Day Progress</span>
                          <span>{Math.round(((metrics.currentHour ?? 0) + 1) / 24 * 100)}%</span>
                        </div>
                        <div className="w-full bg-indigo-100 rounded-full h-2.5">
                          <motion.div
                            initial={{ width: 0 }}
                            animate={{ width: `${((metrics.currentHour ?? 0) + 1) / 24 * 100}%` }}
                            transition={{ duration: 1.5, ease: 'easeOut' }}
                            className="h-2.5 rounded-full bg-gradient-to-r from-primary-500 to-indigo-600"
                          />
                        </div>
                      </div>
                    </motion.div>
                  )}
                  <div className="glass-card p-8 bg-gradient-to-br from-indigo-900 to-slate-900 text-white rounded-3xl relative overflow-hidden shadow-2xl">
                    <div className="absolute top-0 right-0 w-64 h-64 bg-primary-500 rounded-full blur-[100px] opacity-30 -z-10"></div>
                    <h2 className="text-3xl font-bold mb-2">System Status: Stable</h2>
                    <p className="text-slate-300 max-w-2xl text-lg">All UPI gateways are operating normally. Transaction volume is expected to peak in approximately 3 hours.</p>
                    <button 
                      onClick={() => setActiveTab('analytics')}
                      className="mt-6 px-6 py-3 bg-white text-slate-900 rounded-full font-bold text-sm hover:bg-slate-100 transition-colors shadow-lg"
                    >
                      View Detailed Analytics
                    </button>
                  </div>
                </motion.div>
              )}

              {activeTab === 'analytics' && (
                <motion.div 
                  key="analytics-view"
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -20 }}
                  transition={{ duration: 0.4 }}
                  className="grid grid-cols-1 lg:grid-cols-3 gap-6 mt-8"
                >
                {/* Main Trend Chart */}
                <div className="glass-card p-6 lg:col-span-2">
                  <div className="flex justify-between items-center mb-6">
                    <h3 className="text-lg font-bold text-slate-900">Transaction Volume vs Failures</h3>
                    <button className="text-sm text-primary-600 font-medium hover:text-primary-700 flex items-center gap-1">
                      View Report <ArrowUpRight size={16} />
                    </button>
                  </div>
                  <div className="h-72 w-full">
                    {chartsData && (
                    <ResponsiveContainer width="100%" height="100%">
                      <AreaChart data={chartsData.trendData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                        <defs>
                          <linearGradient id="colorVolume" x1="0" y1="0" x2="0" y2="1">
                            <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.2}/>
                            <stop offset="95%" stopColor="#3b82f6" stopOpacity={0}/>
                          </linearGradient>
                          <linearGradient id="colorFailures" x1="0" y1="0" x2="0" y2="1">
                            <stop offset="5%" stopColor="#ef4444" stopOpacity={0.2}/>
                            <stop offset="95%" stopColor="#ef4444" stopOpacity={0}/>
                          </linearGradient>
                        </defs>
                        <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                        <XAxis dataKey="time" axisLine={false} tickLine={false} tick={{fill: '#64748b', fontSize: 12}} dy={10} />
                        <YAxis axisLine={false} tickLine={false} tick={{fill: '#64748b', fontSize: 12}} />
                        <RechartsTooltip 
                          contentStyle={{ borderRadius: '12px', border: 'none', boxShadow: '0 10px 25px -5px rgba(0, 0, 0, 0.1)' }}
                        />
                        <Area type="monotone" dataKey="volume" stroke="#3b82f6" strokeWidth={3} fillOpacity={1} fill="url(#colorVolume)" />
                        <Area type="monotone" dataKey="failures" stroke="#ef4444" strokeWidth={2} fillOpacity={1} fill="url(#colorFailures)" />
                      </AreaChart>
                    </ResponsiveContainer>
                    )}
                  </div>
                </div>

                {/* App Distribution */}
                <div className="glass-card p-6">
                  <h3 className="text-lg font-bold text-slate-900 mb-6">Volume by App</h3>
                  <div className="h-64 w-full">
                    {chartsData && (
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={chartsData.appData} layout="vertical" margin={{ top: 0, right: 0, left: 0, bottom: 0 }}>
                        <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#e2e8f0" />
                        <XAxis type="number" hide />
                        <YAxis dataKey="name" type="category" axisLine={false} tickLine={false} tick={{fill: '#475569', fontSize: 13, fontWeight: 500}} width={70} />
                        <RechartsTooltip cursor={{fill: 'transparent'}} contentStyle={{ borderRadius: '8px', border: 'none', boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)' }} />
                        <Bar dataKey="value" fill="#3b82f6" radius={[0, 6, 6, 0]} barSize={24} />
                      </BarChart>
                    </ResponsiveContainer>
                    )}
                  </div>
                  
                  <div className="mt-4 pt-4 border-t border-slate-100 flex justify-between items-center">
                    <div className="flex items-center gap-2">
                      <div className="w-3 h-3 rounded-full bg-primary-500"></div>
                      <span className="text-sm text-slate-600 font-medium">Total Volume</span>
                    </div>
                  </div>
                </div>

                {/* Failure Reasons Pie Chart */}
                <div className="glass-card p-6 lg:col-span-3 grid grid-cols-1 md:grid-cols-2 gap-8 items-center">
                  <div>
                    <h3 className="text-lg font-bold text-slate-900 mb-2">Transaction Failure Analysis</h3>
                    <p className="text-sm text-slate-500 mb-6">Breakdown of the top reasons for transaction failures across all UPI applications.</p>
                    
                    <div className="space-y-4">
                      {chartsData?.failureData.map((entry, index) => (
                        <div key={index} className="flex items-center justify-between p-3 rounded-xl hover:bg-slate-50 transition-colors">
                          <div className="flex items-center gap-3">
                            <div className="w-3 h-3 rounded-full shadow-sm" style={{ backgroundColor: COLORS[index % COLORS.length] }}></div>
                            <span className="text-sm font-semibold text-slate-700">{entry.name}</span>
                          </div>
                          <span className="text-sm font-bold text-slate-900">{entry.value}%</span>
                        </div>
                      ))}
                    </div>
                  </div>
                  <div className="h-64 w-full">
                    {chartsData && (
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie
                          data={chartsData.failureData}
                          cx="50%"
                          cy="50%"
                          innerRadius={60}
                          outerRadius={90}
                          paddingAngle={5}
                          dataKey="value"
                        >
                          {chartsData.failureData.map((_entry, index) => (
                            <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                          ))}
                        </Pie>
                        <RechartsTooltip contentStyle={{ borderRadius: '8px', border: 'none', boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)' }} />
                      </PieChart>
                    </ResponsiveContainer>
                    )}
                  </div>
                </div>
              </motion.div>
              )}

              {activeTab === 'risk' && (
                <motion.div 
                  key="risk-view"
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -20 }}
                  transition={{ duration: 0.4 }}
                  className="mt-8"
                >
                  <div className="glass-card p-0 overflow-hidden">
                    <div className="p-6 border-b border-slate-100 flex justify-between items-center">
                      <h3 className="text-lg font-bold text-slate-900">High-Risk Users & Anomalies</h3>
                      <button className="text-sm font-medium text-primary-600 hover:text-primary-700 bg-primary-50 px-4 py-2 rounded-lg">Export Report</button>
                    </div>
                    <div className="overflow-x-auto">
                      <table className="w-full text-left border-collapse">
                        <thead>
                          <tr className="bg-slate-50 text-slate-500 text-xs uppercase tracking-wider">
                            <th className="p-4 font-semibold">User ID</th>
                            <th className="p-4 font-semibold">Affected App</th>
                            <th className="p-4 font-semibold">Failure Rate</th>
                            <th className="p-4 font-semibold">Last Transaction</th>
                            <th className="p-4 font-semibold">Status</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100">
                          {chartsData?.riskData.map((row, i) => (
                            <tr key={i} className="hover:bg-slate-50/50 transition-colors">
                              <td className="p-4 text-sm font-bold text-slate-900">{row.id}</td>
                              <td className="p-4 text-sm text-slate-600">{row.app}</td>
                              <td className="p-4 text-sm text-red-500 font-semibold">{row.failRate}</td>
                              <td className="p-4 text-sm text-slate-500">{row.lastTx}</td>
                              <td className="p-4">
                                <span className={`px-3 py-1 rounded-full text-xs font-bold ${
                                  row.status === 'Blocked' ? 'bg-red-100 text-red-700' : 
                                  row.status === 'Flagged' ? 'bg-amber-100 text-amber-700' : 
                                  'bg-blue-100 text-blue-700'
                                }`}>
                                  {row.status}
                                </span>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                </motion.div>
              )}

              {activeTab === 'intelligence' && (
                <motion.div 
                  key="intelligence-view"
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -20 }}
                  transition={{ duration: 0.4 }}
                  className="grid grid-cols-1 md:grid-cols-3 gap-6 mt-8"
                >
                  {appIntel?.map((app, idx) => (
                    <motion.div 
                      key={app.id}
                      initial={{ opacity: 0, y: 30 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ duration: 0.5, delay: idx * 0.1 }}
                      whileHover={{ y: -5, scale: 1.01 }}
                      className="glass-card p-6 border-t-4 shadow-xl hover:shadow-2xl transition-all"
                      style={{ borderTopColor: app.brandColor }}
                    >
                      <div className="flex items-center gap-4 mb-6">
                        <div className="w-16 h-16 bg-white rounded-2xl flex items-center justify-center shadow-sm p-3">
                          <img src={app.logoUrl} alt={app.name} className="w-full h-full object-contain" />
                        </div>
                        <div>
                          <h3 className="text-xl font-bold text-slate-900">{app.name}</h3>
                          <p className="text-xs font-semibold text-slate-500 uppercase tracking-widest">Merchant App</p>
                        </div>
                      </div>
                      
                      <div className="space-y-6">
                        <div>
                          <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-3">Core Specifications</h4>
                          <ul className="space-y-2">
                            {app.specs.map((spec, i) => (
                              <li key={i} className="flex items-start gap-2 text-sm text-slate-700">
                                <span className="w-1.5 h-1.5 rounded-full mt-1.5 flex-shrink-0" style={{ backgroundColor: app.brandColor }}></span>
                                {spec}
                              </li>
                            ))}
                          </ul>
                        </div>
                        
                        <div className="pt-4 border-t border-slate-100">
                          <h4 className="text-xs font-bold text-red-400 uppercase tracking-wider mb-3">Known Drawbacks</h4>
                          <ul className="space-y-2">
                            {app.drawbacks.map((drawback, i) => (
                              <li key={i} className="flex items-start gap-2 text-sm text-slate-600 bg-red-50/50 p-2 rounded-lg border border-red-100/50">
                                <AlertTriangle size={14} className="text-red-500 mt-0.5 flex-shrink-0" />
                                <span>{drawback}</span>
                              </li>
                            ))}
                          </ul>
                        </div>
                      </div>
                    </motion.div>
                  ))}
                </motion.div>
              )}

              {activeTab === 'reports' && animatedReports && (
                <motion.div 
                  key="animated-reports-view"
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -20 }}
                  transition={{ duration: 0.4 }}
                  className="mt-8 grid grid-cols-1 xl:grid-cols-2 gap-8"
                >
                  {/* Chart 1: Stacked Failure Distribution */}
                  <motion.div 
                    initial={{ opacity: 0, scale: 0.95 }}
                    animate={{ opacity: 1, scale: 1 }}
                    transition={{ duration: 0.5, delay: 0.1 }}
                    className="glass-card p-6"
                  >
                    <h3 className="text-lg font-bold text-slate-900 mb-6">Failure Reason Distribution</h3>
                    <div className="h-72 w-full">
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={animatedReports.failureDistribution} margin={{ top: 20, right: 30, left: 0, bottom: 0 }}>
                          <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                          <XAxis dataKey="app" axisLine={false} tickLine={false} tick={{fill: '#64748b', fontSize: 12}} dy={10} />
                          <YAxis axisLine={false} tickLine={false} tick={{fill: '#64748b', fontSize: 12}} />
                          <RechartsTooltip contentStyle={{ borderRadius: '12px', border: 'none', boxShadow: '0 10px 25px -5px rgba(0, 0, 0, 0.1)' }} />
                          <Legend wrapperStyle={{ paddingTop: '20px' }} />
                          <Bar dataKey="serverTimeout" stackId="a" fill="#ef4444" name="Server Timeout" radius={[0, 0, 0, 0]} />
                          <Bar dataKey="bankDecline" stackId="a" fill="#f59e0b" name="Bank Decline" radius={[0, 0, 0, 0]} />
                          <Bar dataKey="networkIssue" stackId="a" fill="#3b82f6" name="Network Issue" radius={[6, 6, 0, 0]} />
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  </motion.div>

                  {/* Chart 2: Peak Load Area */}
                  <motion.div 
                    initial={{ opacity: 0, scale: 0.95 }}
                    animate={{ opacity: 1, scale: 1 }}
                    transition={{ duration: 0.5, delay: 0.2 }}
                    className="glass-card p-6"
                  >
                    <h3 className="text-lg font-bold text-slate-900 mb-6">24-Hour Peak Load Analysis</h3>
                    <div className="h-72 w-full">
                      <ResponsiveContainer width="100%" height="100%">
                        <AreaChart data={animatedReports.peakLoad} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                          <defs>
                            <linearGradient id="colorPeak" x1="0" y1="0" x2="0" y2="1">
                              <stop offset="5%" stopColor="#8b5cf6" stopOpacity={0.4}/>
                              <stop offset="95%" stopColor="#8b5cf6" stopOpacity={0}/>
                            </linearGradient>
                          </defs>
                          <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                          <XAxis dataKey="hour" axisLine={false} tickLine={false} tick={{fill: '#64748b', fontSize: 12}} dy={10} />
                          <YAxis axisLine={false} tickLine={false} tick={{fill: '#64748b', fontSize: 12}} />
                          <RechartsTooltip contentStyle={{ borderRadius: '12px', border: 'none', boxShadow: '0 10px 25px -5px rgba(0, 0, 0, 0.1)' }} />
                          <Area type="monotone" dataKey="volume" stroke="#8b5cf6" strokeWidth={3} fillOpacity={1} fill="url(#colorPeak)" name="Transaction Volume" />
                        </AreaChart>
                      </ResponsiveContainer>
                    </div>
                  </motion.div>

                  {/* Chart 3: Reliability Ranking */}
                  <motion.div 
                    initial={{ opacity: 0, scale: 0.95 }}
                    animate={{ opacity: 1, scale: 1 }}
                    transition={{ duration: 0.5, delay: 0.3 }}
                    className="glass-card p-6"
                  >
                    <h3 className="text-lg font-bold text-slate-900 mb-6">App Reliability Score Ranking</h3>
                    <div className="h-72 w-full">
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={animatedReports.reliabilityScores} layout="vertical" margin={{ top: 0, right: 30, left: 0, bottom: 0 }}>
                          <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#e2e8f0" />
                          <XAxis type="number" domain={[0, 100]} hide />
                          <YAxis dataKey="app" type="category" axisLine={false} tickLine={false} tick={{fill: '#475569', fontSize: 13, fontWeight: 500}} width={80} />
                          <RechartsTooltip cursor={{fill: 'transparent'}} contentStyle={{ borderRadius: '8px', border: 'none', boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)' }} />
                          <Bar dataKey="score" fill="#10b981" radius={[0, 6, 6, 0]} barSize={32} name="Reliability Score (%)">
                            {animatedReports.reliabilityScores.map((entry, index) => (
                              <Cell key={`cell-${index}`} fill={entry.score > 96 ? '#10b981' : (entry.score > 94 ? '#f59e0b' : '#ef4444')} />
                            ))}
                          </Bar>
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  </motion.div>

                  {/* Chart 4: Risk Profile Donut */}
                  <motion.div 
                    initial={{ opacity: 0, scale: 0.95 }}
                    animate={{ opacity: 1, scale: 1 }}
                    transition={{ duration: 0.5, delay: 0.4 }}
                    className="glass-card p-6"
                  >
                    <h3 className="text-lg font-bold text-slate-900 mb-6">User Risk Segmentation</h3>
                    <div className="h-72 w-full flex items-center justify-center">
                      <ResponsiveContainer width="100%" height="100%">
                        <PieChart>
                          <Pie
                            data={animatedReports.riskTiers}
                            cx="50%"
                            cy="50%"
                            innerRadius={70}
                            outerRadius={100}
                            paddingAngle={5}
                            dataKey="value"
                            label={({name, percent}) => `${name} ${(percent * 100).toFixed(0)}%`}
                          >
                            {animatedReports.riskTiers.map((entry, index) => (
                              <Cell key={`cell-${index}`} fill={entry.color} />
                            ))}
                          </Pie>
                          <RechartsTooltip contentStyle={{ borderRadius: '8px', border: 'none', boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)' }} />
                        </PieChart>
                      </ResponsiveContainer>
                    </div>
                  </motion.div>
                </motion.div>
              )}

              {activeTab === 'safety' && trafficSafety && (
                <motion.div 
                  key="safety-view"
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -20 }}
                  transition={{ duration: 0.4 }}
                  className="mt-8 space-y-6"
                >
                  {/* Live Clock & Current Status Banner */}
                  <motion.div 
                    initial={{ opacity: 0, scale: 0.95 }}
                    animate={{ opacity: 1, scale: 1 }}
                    transition={{ duration: 0.5 }}
                    className="glass-card p-6 bg-gradient-to-r from-slate-900 via-indigo-950 to-slate-900 text-white rounded-3xl relative overflow-hidden"
                  >
                    <div className="absolute top-0 right-0 w-48 h-48 bg-indigo-500 rounded-full blur-[80px] opacity-20"></div>
                    <div className="absolute bottom-0 left-0 w-32 h-32 bg-emerald-500 rounded-full blur-[60px] opacity-15"></div>
                    
                    <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4 relative z-10">
                      <div className="flex items-center gap-5">
                        <div className="relative">
                          <div className="w-16 h-16 rounded-2xl bg-white/10 backdrop-blur-sm flex items-center justify-center border border-white/10">
                            <Clock className="w-8 h-8 text-indigo-300" />
                          </div>
                          <motion.div 
                            className="absolute -top-1 -right-1 w-4 h-4 bg-emerald-400 rounded-full border-2 border-slate-900"
                            animate={{ scale: [1, 1.3, 1], opacity: [1, 0.7, 1] }}
                            transition={{ duration: 2, repeat: Infinity }}
                          />
                        </div>
                        <div>
                          <div className="text-3xl font-black tracking-tight font-mono">
                            {liveTime.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: true })}
                          </div>
                          <p className="text-indigo-300 text-sm mt-0.5">Live Transaction Monitor • {timeRange === 1 ? 'Today' : `Last ${timeRange} Days`}</p>
                        </div>
                      </div>
                      
                      {(() => {
                        const currentHour = liveTime.getHours();
                        const currentData = trafficSafety.hourlyTraffic.find(h => h.hourNum === currentHour);
                        const level = currentData?.safetyLevel || 'safe';
                        const colors = { safe: 'bg-emerald-500', moderate: 'bg-amber-500', risky: 'bg-red-500' };
                        const icons = { safe: <ShieldCheck className="w-5 h-5" />, moderate: <Shield className="w-5 h-5" />, risky: <ShieldAlert className="w-5 h-5" /> };
                        const labels = { safe: 'SAFE TO TRANSACT', moderate: 'USE CAUTION', risky: 'HIGH RISK PERIOD' };
                        return (
                          <motion.div 
                            key={level}
                            initial={{ scale: 0.9, opacity: 0 }}
                            animate={{ scale: 1, opacity: 1 }}
                            className={`${colors[level]} px-5 py-3 rounded-2xl flex items-center gap-3 shadow-lg`}
                          >
                            {icons[level]}
                            <div>
                              <div className="text-xs font-bold opacity-80">RIGHT NOW</div>
                              <div className="text-sm font-extrabold">{labels[level]}</div>
                            </div>
                            <div className="text-right ml-3 border-l border-white/20 pl-3">
                              <div className="text-lg font-black">{currentData?.failureRate || 0}%</div>
                              <div className="text-[10px] opacity-70">Fail Rate</div>
                            </div>
                          </motion.div>
                        );
                      })()}
                    </div>
                  </motion.div>

                  {/* 24-Hour Safety Timeline Chart */}
                  <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
                    <motion.div 
                      initial={{ opacity: 0, y: 20 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: 0.1 }}
                      className="glass-card p-6 xl:col-span-2"
                    >
                      <div className="flex justify-between items-center mb-4">
                        <div>
                          <h3 className="text-lg font-bold text-slate-900">24-Hour Safety Timeline</h3>
                          <p className="text-xs text-slate-500 mt-0.5">Failure rate by hour — <span className="text-emerald-600 font-bold">●</span> Safe  <span className="text-amber-500 font-bold">●</span> Moderate  <span className="text-red-500 font-bold">●</span> Risky</p>
                        </div>
                        <button
                          onClick={() => setIsAutoAnimating(!isAutoAnimating)}
                          className={`px-3 py-1.5 rounded-lg text-xs font-bold flex items-center gap-1.5 transition-colors ${isAutoAnimating ? 'bg-indigo-100 text-indigo-700' : 'bg-slate-100 text-slate-600'}`}
                        >
                          <Zap size={12} /> {isAutoAnimating ? 'Auto-Playing' : 'Paused'}
                        </button>
                      </div>
                      <div className="h-80 w-full">
                        <ResponsiveContainer width="100%" height="100%">
                          <ComposedChart data={trafficSafety.hourlyTraffic} margin={{ top: 10, right: 10, left: -10, bottom: 0 }}>
                            <defs>
                              <linearGradient id="safeGrad" x1="0" y1="0" x2="0" y2="1">
                                <stop offset="5%" stopColor="#10b981" stopOpacity={0.3}/>
                                <stop offset="95%" stopColor="#10b981" stopOpacity={0}/>
                              </linearGradient>
                            </defs>
                            <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                            <XAxis dataKey="hour" axisLine={false} tickLine={false} tick={{fill: '#64748b', fontSize: 10}} dy={10} interval={2} />
                            <YAxis axisLine={false} tickLine={false} tick={{fill: '#64748b', fontSize: 11}} label={{ value: 'Failure %', angle: -90, position: 'insideLeft', style: { fill: '#94a3b8', fontSize: 11 } }} />
                            <RechartsTooltip 
                              contentStyle={{ borderRadius: '16px', border: 'none', boxShadow: '0 20px 40px -5px rgba(0,0,0,0.15)', padding: '12px 16px' }}
                              formatter={(value: number, name: string) => [`${value}%`, name === 'failureRate' ? 'Failure Rate' : name]}
                              labelFormatter={(label) => `🕐 ${label}`}
                            />
                            <Bar dataKey="failureRate" name="Failure Rate" radius={[4, 4, 0, 0]} barSize={20}>
                              {trafficSafety.hourlyTraffic.map((entry, index) => (
                                <Cell 
                                  key={`cell-${index}`} 
                                  fill={entry.safetyLevel === 'safe' ? '#10b981' : entry.safetyLevel === 'moderate' ? '#f59e0b' : '#ef4444'}
                                  opacity={index === animatedHourIndex ? 1 : 0.6}
                                  stroke={index === animatedHourIndex ? '#1e293b' : 'none'}
                                  strokeWidth={index === animatedHourIndex ? 2 : 0}
                                />
                              ))}
                            </Bar>
                            <Line type="monotone" dataKey="failureRate" stroke="#6366f1" strokeWidth={2} dot={false} strokeDasharray="5 5" />
                            <ReferenceLine x={`${String(liveTime.getHours()).padStart(2, '0')}:00`} stroke="#6366f1" strokeWidth={2} strokeDasharray="3 3" label={{ value: "NOW", position: "top", fill: "#6366f1", fontWeight: 700, fontSize: 11 }} />
                          </ComposedChart>
                        </ResponsiveContainer>
                      </div>
                    </motion.div>

                    {/* Animated Hour Detail Card */}
                    <motion.div 
                      initial={{ opacity: 0, y: 20 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: 0.2 }}
                      className="glass-card p-6 flex flex-col"
                    >
                      <h3 className="text-sm font-bold text-slate-400 uppercase tracking-wider mb-3">Hour Spotlight</h3>
                      <AnimatePresence mode="wait">
                        {trafficSafety.hourlyTraffic[animatedHourIndex] && (
                          <motion.div
                            key={animatedHourIndex}
                            initial={{ opacity: 0, x: 20 }}
                            animate={{ opacity: 1, x: 0 }}
                            exit={{ opacity: 0, x: -20 }}
                            transition={{ duration: 0.3 }}
                            className="flex-1 flex flex-col"
                          >
                            {(() => {
                              const h = trafficSafety.hourlyTraffic[animatedHourIndex];
                              const bgColors = { safe: 'from-emerald-50 to-emerald-100/50 border-emerald-200', moderate: 'from-amber-50 to-amber-100/50 border-amber-200', risky: 'from-red-50 to-red-100/50 border-red-200' };
                              const textColors = { safe: 'text-emerald-700', moderate: 'text-amber-700', risky: 'text-red-700' };
                              return (
                                <>
                                  <div className={`bg-gradient-to-br ${bgColors[h.safetyLevel]} border rounded-2xl p-5 mb-4`}>
                                    <div className="text-3xl font-black text-slate-900">{h.hour}</div>
                                    <div className={`text-sm font-extrabold uppercase mt-1 ${textColors[h.safetyLevel]}`}>
                                      {h.safetyLevel === 'safe' ? '✅ Safe Window' : h.safetyLevel === 'moderate' ? '⚠️ Moderate Risk' : '🚨 High Risk'}
                                    </div>
                                  </div>
                                  <div className="grid grid-cols-2 gap-3 mb-4">
                                    <div className="bg-slate-50 rounded-xl p-3 text-center">
                                      <div className="text-xs text-slate-500 font-medium">Volume</div>
                                      <div className="text-lg font-black text-slate-900">{h.totalVolume.toLocaleString()}</div>
                                    </div>
                                    <div className="bg-slate-50 rounded-xl p-3 text-center">
                                      <div className="text-xs text-slate-500 font-medium">Fail Rate</div>
                                      <div className={`text-lg font-black ${textColors[h.safetyLevel]}`}>{h.failureRate}%</div>
                                    </div>
                                  </div>
                                  <div className="space-y-2 flex-1">
                                    <div className="text-xs font-bold text-slate-400 uppercase tracking-wider">Per App</div>
                                    {Object.entries(h.appBreakdown).map(([app, data]) => (
                                      <div key={app} className="flex items-center justify-between bg-white border border-slate-100 rounded-xl px-3 py-2 shadow-sm">
                                        <span className="text-sm font-bold text-slate-700">{app}</span>
                                        <div className="flex items-center gap-2">
                                          <div className={`w-2 h-2 rounded-full ${data.safetyLevel === 'safe' ? 'bg-emerald-500' : data.safetyLevel === 'moderate' ? 'bg-amber-500' : 'bg-red-500'}`}></div>
                                          <span className="text-sm font-mono font-bold text-slate-600">{data.failureRate}%</span>
                                        </div>
                                      </div>
                                    ))}
                                  </div>
                                </>
                              );
                            })()}
                          </motion.div>
                        )}
                      </AnimatePresence>
                    </motion.div>
                  </div>

                  {/* Day of Week Heatmap + Safe Windows */}
                  <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                    {/* Day Safety Heatmap */}
                    <motion.div 
                      initial={{ opacity: 0, y: 20 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: 0.3 }}
                      className="glass-card p-6"
                    >
                      <h3 className="text-lg font-bold text-slate-900 mb-2">Weekly Safety Pattern</h3>
                      <p className="text-xs text-slate-500 mb-5">Failure rates by day of the week</p>
                      <div className="grid grid-cols-7 gap-2">
                        {trafficSafety.daySafety.map((d, i) => {
                          const bg = d.safetyLevel === 'safe' ? 'bg-emerald-500' : d.safetyLevel === 'moderate' ? 'bg-amber-500' : 'bg-red-500';
                          const bgLight = d.safetyLevel === 'safe' ? 'bg-emerald-50 border-emerald-200' : d.safetyLevel === 'moderate' ? 'bg-amber-50 border-amber-200' : 'bg-red-50 border-red-200';
                          return (
                            <motion.div 
                              key={d.day}
                              initial={{ opacity: 0, scale: 0.8 }}
                              animate={{ opacity: 1, scale: 1 }}
                              transition={{ delay: 0.4 + i * 0.05 }}
                              className={`${bgLight} border rounded-xl p-3 text-center cursor-default hover:shadow-md transition-shadow`}
                            >
                              <div className="text-xs font-bold text-slate-600 mb-2">{d.day}</div>
                              <div className={`w-8 h-8 ${bg} rounded-lg mx-auto mb-2 flex items-center justify-center shadow-sm`}>
                                <span className="text-white text-xs font-black">{d.failureRate}%</span>
                              </div>
                              <div className="text-[10px] text-slate-500">{(d.volume / 1000).toFixed(1)}k txn</div>
                            </motion.div>
                          );
                        })}
                      </div>
                    </motion.div>

                    {/* Safe/Risky Windows */}
                    <motion.div 
                      initial={{ opacity: 0, y: 20 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: 0.4 }}
                      className="glass-card p-6"
                    >
                      <h3 className="text-lg font-bold text-slate-900 mb-5">Recommended Windows</h3>
                      
                      <div className="space-y-4">
                        <div>
                          <div className="flex items-center gap-2 mb-3">
                            <ShieldCheck className="w-5 h-5 text-emerald-600" />
                            <span className="text-sm font-bold text-emerald-700">Safest Times to Transact</span>
                          </div>
                          <div className="flex flex-wrap gap-2">
                            {trafficSafety.safestWindows.map((w, i) => (
                              <motion.span 
                                key={i}
                                initial={{ opacity: 0, scale: 0.8 }}
                                animate={{ opacity: 1, scale: 1 }}
                                transition={{ delay: 0.5 + i * 0.1 }}
                                className="bg-emerald-50 text-emerald-700 border border-emerald-200 px-4 py-2 rounded-xl text-sm font-bold shadow-sm"
                              >
                                🟢 {w}
                              </motion.span>
                            ))}
                          </div>
                        </div>

                        <div className="border-t border-slate-100 pt-4">
                          <div className="flex items-center gap-2 mb-3">
                            <ShieldAlert className="w-5 h-5 text-red-600" />
                            <span className="text-sm font-bold text-red-700">Avoid if Possible</span>
                          </div>
                          <div className="flex flex-wrap gap-2">
                            {trafficSafety.riskiestWindows.map((w, i) => (
                              <motion.span 
                                key={i}
                                initial={{ opacity: 0, scale: 0.8 }}
                                animate={{ opacity: 1, scale: 1 }}
                                transition={{ delay: 0.6 + i * 0.1 }}
                                className="bg-red-50 text-red-700 border border-red-200 px-4 py-2 rounded-xl text-sm font-bold shadow-sm"
                              >
                                🔴 {w}
                              </motion.span>
                            ))}
                          </div>
                        </div>

                        <div className="border-t border-slate-100 pt-4">
                          <div className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-3">Quick Summary</div>
                          <div className="grid grid-cols-3 gap-3">
                            <div className="bg-emerald-50 rounded-xl p-3 text-center border border-emerald-100">
                              <div className="text-2xl font-black text-emerald-700">{trafficSafety.summary.safeHoursCount}</div>
                              <div className="text-[10px] font-bold text-emerald-600 mt-0.5">SAFE HOURS</div>
                            </div>
                            <div className="bg-amber-50 rounded-xl p-3 text-center border border-amber-100">
                              <div className="text-2xl font-black text-amber-700">{trafficSafety.summary.moderateHoursCount}</div>
                              <div className="text-[10px] font-bold text-amber-600 mt-0.5">MODERATE</div>
                            </div>
                            <div className="bg-red-50 rounded-xl p-3 text-center border border-red-100">
                              <div className="text-2xl font-black text-red-700">{trafficSafety.summary.riskyHoursCount}</div>
                              <div className="text-[10px] font-bold text-red-600 mt-0.5">RISKY</div>
                            </div>
                          </div>
                        </div>
                      </div>
                    </motion.div>
                  </div>

                  {/* Per-App Safety Scores */}
                  <motion.div 
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.5 }}
                    className="grid grid-cols-1 md:grid-cols-3 gap-6"
                  >
                    {trafficSafety.appSafetyScores.map((app, idx) => {
                      const scoreColor = app.safetyScore >= 96 ? 'text-emerald-600' : app.safetyScore >= 94 ? 'text-amber-600' : 'text-red-600';
                      const ringColor = app.safetyScore >= 96 ? 'border-emerald-400' : app.safetyScore >= 94 ? 'border-amber-400' : 'border-red-400';
                      const bgGrad = app.safetyScore >= 96 ? 'from-emerald-50' : app.safetyScore >= 94 ? 'from-amber-50' : 'from-red-50';
                      return (
                        <motion.div
                          key={app.app}
                          initial={{ opacity: 0, y: 30 }}
                          animate={{ opacity: 1, y: 0 }}
                          transition={{ delay: 0.6 + idx * 0.1 }}
                          whileHover={{ y: -4, scale: 1.01 }}
                          className={`glass-card p-6 bg-gradient-to-br ${bgGrad} to-white border hover:shadow-xl transition-all`}
                        >
                          <div className="flex items-center justify-between mb-4">
                            <h4 className="text-lg font-extrabold text-slate-900">{app.app}</h4>
                            <div className={`w-14 h-14 rounded-full border-4 ${ringColor} flex items-center justify-center bg-white shadow-sm`}>
                              <span className={`text-sm font-black ${scoreColor}`}>{app.safetyScore}</span>
                            </div>
                          </div>
                          <div className="space-y-3">
                            <div className="flex justify-between items-center">
                              <span className="text-sm text-slate-500">Failure Rate</span>
                              <span className="text-sm font-bold text-slate-800">{app.overallFailureRate}%</span>
                            </div>
                            <div className="flex justify-between items-center">
                              <span className="text-sm text-slate-500">Best Hour</span>
                              <span className="text-sm font-bold text-emerald-600">🕐 {app.bestHour}</span>
                            </div>
                            <div className="flex justify-between items-center">
                              <span className="text-sm text-slate-500">Best Rate</span>
                              <span className="text-sm font-bold text-emerald-600">{app.bestHourRate}%</span>
                            </div>
                            <div className="w-full bg-slate-200 rounded-full h-2 mt-2">
                              <motion.div 
                                initial={{ width: 0 }}
                                animate={{ width: `${app.safetyScore}%` }}
                                transition={{ duration: 1.5, delay: 0.8 + idx * 0.1 }}
                                className={`h-2 rounded-full ${app.safetyScore >= 96 ? 'bg-emerald-500' : app.safetyScore >= 94 ? 'bg-amber-500' : 'bg-red-500'}`}
                              />
                            </div>
                          </div>
                        </motion.div>
                      );
                    })}
                  </motion.div>
                </motion.div>
              )}

              {activeTab === 'chat' && (
              /* AI Chatbot View */
              <motion.div 
                key="chat"
                initial={{ opacity: 0, scale: 0.98 }}
                animate={{ opacity: 1, scale: 1 }}
                exit={{ opacity: 0, scale: 0.98 }}
                transition={{ duration: 0.4 }}
                className="glass-card flex flex-col h-[600px] mt-4 border border-indigo-100 shadow-xl shadow-indigo-900/5 relative overflow-hidden"
              >
                <div className="absolute top-0 right-0 w-64 h-64 bg-indigo-50 rounded-full blur-3xl opacity-50 -z-10"></div>
                
                <div className="p-5 border-b border-slate-100 flex items-center gap-3 bg-white/50 backdrop-blur-sm">
                  <div className="w-10 h-10 bg-gradient-to-br from-indigo-500 to-purple-600 rounded-xl flex items-center justify-center shadow-md">
                    <Bot className="text-white w-6 h-6" />
                  </div>
                  <div>
                    <h2 className="font-bold text-slate-900">Gemini Data Analyst</h2>
                    <p className="text-xs text-slate-500 flex items-center gap-1">
                      <span className="w-2 h-2 rounded-full bg-green-500"></span> Online
                    </p>
                  </div>
                </div>
                
                <div className="flex-1 overflow-y-auto p-6 space-y-6 scroll-smooth">
                  {messages.map((msg, i) => (
                    <motion.div 
                      key={i} 
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
                    >
                      {msg.role === 'assistant' && (
                        <div className="w-8 h-8 rounded-full bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center mr-3 flex-shrink-0 mt-1 shadow-sm">
                          <Bot className="text-white w-4 h-4" />
                        </div>
                      )}
                      <div className={`max-w-[80%] rounded-2xl p-4 ${
                        msg.role === 'user' 
                          ? 'bg-primary-600 text-white rounded-tr-sm shadow-md' 
                          : 'bg-slate-100/80 border border-slate-200/50 text-slate-800 rounded-tl-sm shadow-sm'
                      }`}>
                        {msg.role === 'user' ? (
                          <p className="text-[15px] leading-relaxed">{msg.content}</p>
                        ) : (
                          <div className="chat-markdown text-[15px] leading-relaxed" dangerouslySetInnerHTML={{ __html: renderMarkdown(msg.content) }} />
                        )}
                      </div>
                    </motion.div>
                  ))}
                  
                  {isTyping && (
                    <motion.div 
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      className="flex justify-start"
                    >
                      <div className="w-8 h-8 rounded-full bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center mr-3 flex-shrink-0 mt-1 shadow-sm">
                        <Bot className="text-white w-4 h-4" />
                      </div>
                      <div className="bg-slate-100/80 border border-slate-200/50 rounded-2xl rounded-tl-sm p-4 shadow-sm flex items-center gap-1.5 h-[52px]">
                        <motion.div className="w-2 h-2 bg-slate-400 rounded-full" animate={{ y: [0, -5, 0] }} transition={{ duration: 0.6, repeat: Infinity, delay: 0 }} />
                        <motion.div className="w-2 h-2 bg-slate-400 rounded-full" animate={{ y: [0, -5, 0] }} transition={{ duration: 0.6, repeat: Infinity, delay: 0.2 }} />
                        <motion.div className="w-2 h-2 bg-slate-400 rounded-full" animate={{ y: [0, -5, 0] }} transition={{ duration: 0.6, repeat: Infinity, delay: 0.4 }} />
                      </div>
                    </motion.div>
                  )}
                  <div ref={messagesEndRef} />
                </div>
                
                <div className="p-4 bg-white/90 backdrop-blur-xl border-t border-slate-100 relative z-10">
                  {/* Suggested Queries */}
                  {messages.length < 3 && (
                    <div className="flex gap-2 mb-4 overflow-x-auto pb-2 scrollbar-hide">
                      {suggestedQueries.map((query, i) => (
                        <button 
                          key={i}
                          onClick={() => handleSuggestedQuery(query)}
                          className="whitespace-nowrap px-4 py-2 bg-slate-50 hover:bg-slate-100 border border-slate-200 text-slate-600 text-sm rounded-full transition-colors font-medium shadow-sm"
                        >
                          {query}
                        </button>
                      ))}
                    </div>
                  )}
                  <form onSubmit={handleSendMessage} className="relative flex items-center">
                    <input 
                      type="text" 
                      value={chatInput}
                      onChange={(e) => setChatInput(e.target.value)}
                      placeholder="Ask about transaction failures..." 
                      className="w-full bg-slate-50 border border-slate-200 text-slate-900 text-sm rounded-full pl-5 pr-12 py-3.5 focus:outline-none focus:ring-2 focus:ring-primary-500/50 focus:border-primary-500 transition-all shadow-sm"
                    />
                    <button 
                      type="submit" 
                      disabled={!chatInput.trim()}
                      className="absolute right-2 p-2 bg-gradient-to-r from-primary-600 to-indigo-600 text-white rounded-full hover:shadow-lg hover:shadow-indigo-500/30 transition-all disabled:opacity-50 disabled:shadow-none"
                    >
                      <Send size={16} />
                    </button>
                  </form>
                </div>
              </motion.div>
            )}
            </AnimatePresence>

          </div>
        </div>
      </main>
    </div>
  );
};

const SidebarItem = ({ icon, label, active, onClick }: { icon: React.ReactNode, label: string, active: boolean, onClick: () => void }) => (
  <motion.button 
    onClick={onClick}
    whileHover={{ x: 4 }}
    whileTap={{ scale: 0.98 }}
    className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors ${
      active 
        ? 'bg-primary-50 text-primary-700 shadow-sm' 
        : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900'
    }`}
  >
    <div className={active ? 'text-primary-600' : 'text-slate-400'}>{icon}</div>
    {label}
  </motion.button>
);

const MetricCard = ({ title, value, trend, isGood = true }: { title: string, value: string, trend: string, isGood?: boolean }) => (
  <motion.div 
    variants={{
      hidden: { opacity: 0, y: 20 },
      visible: { opacity: 1, y: 0 }
    }}
    whileHover={{ y: -5, scale: 1.02 }}
    className="glass-card p-5 cursor-default shadow-sm hover:shadow-xl hover:shadow-slate-200/50 transition-shadow duration-300"
  >
    <div className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">{title}</div>
    <div className="text-3xl font-extrabold text-slate-900 mb-2">{value}</div>
    <div className={`text-sm font-semibold flex items-center gap-1 ${
      isGood ? 'text-green-600' : 'text-red-500'
    }`}>
      {trend}
    </div>
  </motion.div>
);

export default DashboardPage;
