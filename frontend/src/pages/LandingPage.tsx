import { ArrowRight, BarChart3, ShieldAlert, Clock, Bot, Activity, CheckCircle2 } from 'lucide-react';
import { motion } from 'framer-motion';
import { Link } from 'react-router-dom';

const LandingPage = () => {
  return (
    <div className="min-h-screen bg-slate-50 overflow-hidden font-sans">
      {/* Animated Background Mesh */}
      <div className="absolute inset-0 z-0 overflow-hidden pointer-events-none">
        <div className="absolute top-[-10%] left-[-10%] w-[40%] h-[40%] rounded-full bg-primary-100/60 blur-[120px] animate-pulse"></div>
        <div className="absolute top-[20%] right-[-10%] w-[50%] h-[50%] rounded-full bg-blue-100/50 blur-[120px]"></div>
        <div className="absolute bottom-[-20%] left-[20%] w-[60%] h-[60%] rounded-full bg-indigo-50/70 blur-[120px]"></div>
      </div>

      {/* Navbar */}
      <nav className="relative z-10 container mx-auto px-6 py-6 flex justify-between items-center">
        <div className="flex items-center gap-2">
          <div className="w-10 h-10 bg-primary-600 rounded-xl flex items-center justify-center shadow-lg shadow-primary-500/30">
            <Activity className="text-white w-6 h-6" />
          </div>
          <span className="text-xl font-bold text-slate-900 tracking-tight">PayPulse AI</span>
        </div>
        <div className="hidden md:flex gap-8 text-sm font-medium text-slate-600">
          <a href="#features" className="hover:text-primary-600 transition-colors">Features</a>
          <a href="#how-it-works" className="hover:text-primary-600 transition-colors">How it Works</a>
          <a href="#pricing" className="hover:text-primary-600 transition-colors">Pricing</a>
        </div>
        <Link to="/dashboard" className="bg-slate-900 hover:bg-slate-800 text-white px-5 py-2.5 rounded-full text-sm font-medium transition-all shadow-lg shadow-slate-900/20 hover:shadow-xl hover:-translate-y-0.5">
          Open Dashboard
        </Link>
      </nav>

      {/* Hero Section */}
      <main className="relative z-10 container mx-auto px-6 pt-20 pb-32 flex flex-col items-center text-center">
        <motion.div 
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6 }}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-white border border-slate-200 shadow-sm mb-8 text-sm font-medium text-slate-600"
        >
          <span className="flex h-2 w-2 rounded-full bg-green-500"></span>
          UPI System Monitor is Live
        </motion.div>

        <motion.h1 
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.1 }}
          className="text-5xl md:text-7xl font-extrabold text-slate-900 tracking-tight max-w-4xl leading-[1.1]"
        >
          Smart Financial Behavior & <span className="text-transparent bg-clip-text bg-gradient-to-r from-primary-600 to-indigo-600">Reliability Analyzer</span>
        </motion.h1>

        <motion.p 
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.2 }}
          className="mt-6 text-lg md:text-xl text-slate-600 max-w-2xl leading-relaxed"
        >
          Monitor peak hour transaction surges, analyze app-specific failures, and identify high-risk user segments in real-time with our AI-powered dashboard.
        </motion.p>

        <motion.div 
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.3 }}
          className="mt-10 flex flex-col sm:flex-row gap-4"
        >
          <motion.div whileHover={{ scale: 1.05 }} whileTap={{ scale: 0.95 }}>
            <Link to="/dashboard" className="flex items-center justify-center gap-2 bg-gradient-to-r from-primary-600 to-indigo-600 text-white px-8 py-4 rounded-full text-base font-semibold shadow-xl shadow-indigo-600/25 hover:shadow-indigo-600/40">
              Explore Dashboard <ArrowRight className="w-5 h-5" />
            </Link>
          </motion.div>
          <motion.button 
            whileHover={{ scale: 1.05 }} 
            whileTap={{ scale: 0.95 }}
            className="flex items-center justify-center gap-2 bg-white hover:bg-slate-50 text-slate-700 border border-slate-200 px-8 py-4 rounded-full text-base font-semibold shadow-sm hover:shadow-md"
          >
            View Live Demo
          </motion.button>
        </motion.div>
        
        {/* Dashboard Preview Image/Mockup */}
        <motion.div 
          initial={{ opacity: 0, y: 40 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8, delay: 0.5 }}
          className="mt-20 w-full max-w-5xl glass-panel p-2 md:p-4 rounded-[2rem] mx-auto border-white shadow-2xl relative"
        >
          <div className="absolute inset-0 bg-gradient-to-t from-slate-50 via-transparent to-transparent z-10 h-full w-full rounded-[2rem] pointer-events-none"></div>
          <div className="bg-slate-100/50 rounded-2xl overflow-hidden border border-slate-200 shadow-inner aspect-[16/9] flex items-center justify-center relative">
            <img src="https://images.unsplash.com/photo-1551288049-bebda4e38f71?q=80&w=2070&auto=format&fit=crop" alt="Dashboard Preview" className="w-full h-full object-cover opacity-90" />
            
            {/* Floating UI Elements over the image */}
            <div className="absolute top-1/4 left-10 glass-card p-4 hidden md:flex flex-col gap-1 z-20 animate-bounce" style={{animationDuration: '3s'}}>
              <span className="text-xs text-slate-500 font-bold uppercase">Success Rate</span>
              <span className="text-2xl font-extrabold text-green-600">98.4%</span>
            </div>
          </div>
        </motion.div>
      </main>

      {/* Features Section */}
      <section id="features" className="bg-white py-24 relative z-10 border-t border-slate-100">
        <div className="container mx-auto px-6">
          <motion.div 
            initial={{ opacity: 0, y: 30 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, margin: "-100px" }}
            transition={{ duration: 0.7 }}
            className="text-center mb-16"
          >
            <h2 className="text-3xl md:text-4xl font-bold text-slate-900 mb-4">Enterprise-grade transaction insights</h2>
            <p className="text-slate-600 max-w-2xl mx-auto text-lg">Stop guessing why transactions fail. Get instant visibility into the reliability of your payment infrastructure.</p>
          </motion.div>

          <div className="grid md:grid-cols-3 gap-8 max-w-5xl mx-auto">
            <FeatureCard 
              icon={<BarChart3 className="w-6 h-6 text-primary-600" />}
              title="Real-time Analytics"
              description="Monitor success rates, volume trends, and failure reasons across GPay, PhonePe, and Paytm instantly."
              delay={0.1}
            />
            <FeatureCard 
              icon={<ShieldAlert className="w-6 h-6 text-red-500" />}
              title="Risk Segmentation"
              description="Automatically flag high-risk users who experience disproportionate failure rates to prevent churn."
              delay={0.2}
            />
            <FeatureCard 
              icon={<Bot className="w-6 h-6 text-indigo-600" />}
              title="Gemini AI Assistant"
              description="Ask complex questions about your data in plain English and get instant, context-aware answers."
              delay={0.3}
            />
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-slate-900 text-slate-400 py-12 border-t border-slate-800 relative z-10">
        <div className="container mx-auto px-6 flex flex-col md:flex-row justify-between items-center">
          <div className="flex items-center gap-2 mb-4 md:mb-0">
            <Activity className="text-primary-500 w-5 h-5" />
            <span className="text-lg font-bold text-white tracking-tight">PayPulse AI</span>
          </div>
          <div className="text-sm">
            &copy; {new Date().getFullYear()} PayPulse AI. All rights reserved.
          </div>
        </div>
      </footer>
    </div>
  );
};

const FeatureCard = ({ icon, title, description, delay = 0 }: { icon: React.ReactNode, title: string, description: string, delay?: number }) => (
  <motion.div 
    initial={{ opacity: 0, y: 40 }}
    whileInView={{ opacity: 1, y: 0 }}
    viewport={{ once: true, margin: "-50px" }}
    transition={{ duration: 0.6, delay }}
    whileHover={{ y: -8, scale: 1.02 }}
    className="bg-slate-50 border border-slate-100 rounded-2xl p-8 bg-white shadow-lg shadow-slate-200/40 cursor-default"
  >
    <div className="w-12 h-12 bg-slate-50 rounded-xl flex items-center justify-center shadow-sm mb-6 transition-transform">
      {icon}
    </div>
    <h3 className="text-xl font-bold text-slate-900 mb-3">{title}</h3>
    <p className="text-slate-600 leading-relaxed">{description}</p>
  </motion.div>
);

export default LandingPage;
