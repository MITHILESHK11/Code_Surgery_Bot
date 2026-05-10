import React from 'react';
import { Shield, Zap, Terminal, Github } from 'lucide-react';

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-[#060914] text-slate-200 selection:bg-indigo-500/30">
      {/* Navigation */}
      <nav className="fixed top-0 w-full z-50 border-b border-white/5 bg-black/20 backdrop-blur-xl">
        <div className="max-w-7xl mx-auto px-6 h-20 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-indigo-600 rounded-xl flex items-center justify-center shadow-lg shadow-indigo-500/20">
              <Terminal className="text-white w-6 h-6" />
            </div>
            <span className="text-xl font-bold tracking-tight text-white">Code Surgery Bot</span>
          </div>
          <button className="bg-white/5 hover:bg-white/10 px-5 py-2.5 rounded-full text-sm font-semibold transition-all border border-white/10">
            Sign In
          </button>
        </div>
      </nav>

      {/* Hero Section */}
      <main className="pt-40 pb-20 px-6">
        <div className="max-w-7xl mx-auto text-center">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-indigo-500/10 border border-indigo-500/20 text-indigo-400 text-xs font-bold uppercase tracking-widest mb-8">
            <Zap className="w-3 h-3" /> Powered by AMD MI300X
          </div>
          <h1 className="text-6xl md:text-8xl font-black text-white mb-8 tracking-tighter leading-none">
            Review code at the <br />
            <span className="bg-gradient-to-r from-indigo-400 via-purple-400 to-pink-400 bg-clip-text text-fill-color text-transparent">speed of light.</span>
          </h1>
          <p className="max-w-2xl mx-auto text-slate-400 text-lg md:text-xl mb-12 leading-relaxed">
            The world's most advanced autonomous multi-agent code reviewer. 
            Deep security audits, logic verification, and style perfection — delivered in 60 seconds.
          </p>
          <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
            <button className="w-full sm:w-auto bg-indigo-600 hover:bg-indigo-500 text-white px-8 py-4 rounded-2xl font-bold text-lg shadow-2xl shadow-indigo-600/20 transition-all active:scale-95 flex items-center justify-center gap-3">
              <Github className="w-6 h-6" /> Install on GitHub
            </button>
            <button className="w-full sm:w-auto bg-white/5 hover:bg-white/10 text-white px-8 py-4 rounded-2xl font-bold text-lg border border-white/10 transition-all">
              View Dashboard
            </button>
          </div>
        </div>
      </main>

      {/* Stats/Features Grid */}
      <section className="max-w-7xl mx-auto px-6 py-24 grid md:grid-cols-3 gap-8">
        <div className="bg-white/[0.02] border border-white/5 p-8 rounded-3xl hover:border-indigo-500/30 transition-all group">
          <Shield className="w-12 h-12 text-indigo-500 mb-6 group-hover:scale-110 transition-transform" />
          <h3 className="text-xl font-bold text-white mb-3">Security-First</h3>
          <p className="text-slate-400 leading-relaxed">Advanced vulnerability scanning using deep semantic analysis of every patch.</p>
        </div>
        {/* Add more features here */}
      </section>
    </div>
  );
}
