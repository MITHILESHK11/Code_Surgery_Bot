import React from 'react';
import { Activity, Github, ShieldCheck, Code, AlertTriangle } from 'lucide-react';

const StatCard = ({ title, value, icon: Icon, color }: any) => (
  <div className="bg-white/5 border border-white/10 p-6 rounded-3xl backdrop-blur-xl">
    <div className="flex items-center justify-between mb-4">
      <div className={`p-3 rounded-2xl ${color}`}>
        <Icon className="text-white w-6 h-6" />
      </div>
      <span className="text-slate-500 text-sm font-medium">Last 24h</span>
    </div>
    <h3 className="text-slate-400 text-sm font-medium mb-1">{title}</h3>
    <p className="text-3xl font-bold text-white">{value}</p>
  </div>
);

export default function Dashboard() {
  return (
    <div className="min-h-screen bg-[#060914] text-slate-200 p-8">
      {/* Header */}
      <header className="max-w-7xl mx-auto flex items-center justify-between mb-12">
        <div>
          <h1 className="text-3xl font-bold text-white">Surgery Command Center</h1>
          <p className="text-slate-500">Monitoring 12 active repositories</p>
        </div>
        <div className="flex items-center gap-4">
          <button className="bg-indigo-600 hover:bg-indigo-500 text-white px-6 py-2.5 rounded-xl font-semibold transition-all">
            + New Repository
          </button>
        </div>
      </header>

      {/* Stats Grid */}
      <div className="max-w-7xl mx-auto grid md:grid-cols-4 gap-6 mb-12">
        <StatCard title="Total Reviews" value="1,284" icon={Activity} color="bg-blue-500/20 text-blue-400" />
        <StatCard title="Security Fixes" value="42" icon={ShieldCheck} color="bg-emerald-500/20 text-emerald-400" />
        <StatCard title="Code Quality" value="94%" icon={Code} color="bg-purple-500/20 text-purple-400" />
        <StatCard title="Critical Risks" value="3" icon={AlertTriangle} color="bg-rose-500/20 text-rose-400" />
      </div>

      {/* Active Reviews Table */}
      <div className="max-w-7xl mx-auto bg-white/5 border border-white/10 rounded-3xl overflow-hidden">
        <div className="p-6 border-b border-white/10 flex items-center justify-between">
          <h2 className="text-xl font-bold text-white">Recent Surgeries</h2>
          <span className="text-indigo-400 text-sm font-semibold cursor-pointer">View All</span>
        </div>
        <table className="w-full text-left">
          <thead>
            <tr className="text-slate-500 text-sm border-b border-white/10">
              <th className="p-6 font-medium">Repository</th>
              <th className="p-6 font-medium">Pull Request</th>
              <th className="p-6 font-medium">Status</th>
              <th className="p-6 font-medium">Score</th>
              <th className="p-6 font-medium">Date</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white/5">
            {[
              { repo: 'google/next.js', pr: '#58212', status: 'Completed', score: 98, date: '2m ago' },
              { repo: 'facebook/react', pr: '#28101', status: 'In Progress', score: null, date: 'Just now' },
              { repo: 'amd/vllm', pr: '#102', status: 'Completed', score: 85, date: '1h ago' },
            ].map((row, i) => (
              <tr key={i} className="hover:bg-white/5 transition-colors group">
                <td className="p-6 font-semibold text-white flex items-center gap-3">
                  <Github className="w-5 h-5 text-slate-400" /> {row.repo}
                </td>
                <td className="p-6 text-slate-400 font-mono text-sm">{row.pr}</td>
                <td className="p-6">
                  <span className={`px-3 py-1 rounded-full text-xs font-bold ${
                    row.status === 'Completed' ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20' : 'bg-amber-500/10 text-amber-400 border border-amber-500/20'
                  }`}>
                    {row.status}
                  </span>
                </td>
                <td className="p-6">
                  {row.score ? (
                    <div className="flex items-center gap-2">
                      <div className="w-16 h-1.5 bg-white/10 rounded-full overflow-hidden">
                        <div className="bg-indigo-500 h-full" style={{ width: `${row.score}%` }}></div>
                      </div>
                      <span className="text-sm font-bold text-white">{row.score}</span>
                    </div>
                  ) : <span className="text-slate-600">--</span>}
                </td>
                <td className="p-6 text-slate-500 text-sm">{row.date}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
