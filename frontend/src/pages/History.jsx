import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../services/api';
import { ArrowLeft, Clock, Users, MapPin, Star, Trophy, Quote, AlertCircle, RefreshCw } from 'lucide-react';
import Background from "../components/Background";
import GlassCard from "../components/GlassCard";

export default function History() {
    const navigate = useNavigate();
    const [history, setHistory] = useState([]);
    const [loading, setLoading] = useState(true);
    const [refreshing, setRefreshing] = useState(false);

    const loadHistory = async () => {
        try {
            setRefreshing(true);
            const data = await api.getHistory();
            setHistory(data.history || []);
        } catch (err) {
            console.error("Failed to load history:", err);
        } finally {
            setLoading(false);
            setRefreshing(false);
        }
    };

    useEffect(() => {
        loadHistory();
    }, []);

    return (
        <Background>
            <div className="w-full max-w-2xl space-y-6 pb-20 relative">
                {/* Header */}
                <div className="flex items-center justify-between animate-slide-up">
                    <button
                        onClick={() => navigate('/')}
                        className="flex items-center gap-2 text-white/90 hover:text-white bg-white/10 hover:bg-white/20 px-4 py-2 rounded-xl backdrop-blur-md transition-all text-sm font-semibold border border-white/20"
                    >
                        <ArrowLeft size={16} /> Back to Home
                    </button>
                    <button
                        onClick={loadHistory}
                        disabled={refreshing}
                        className="flex items-center gap-1.5 text-white/90 hover:text-white bg-white/10 hover:bg-white/20 px-3 py-2 rounded-xl backdrop-blur-md transition-all text-xs font-semibold border border-white/20"
                    >
                        <RefreshCw size={14} className={refreshing ? "animate-spin" : ""} /> Refresh
                    </button>
                </div>

                <div className="text-center space-y-2 animate-slide-up">
                    <h2 className="text-3xl font-extrabold text-white drop-shadow-md">
                        Dining Session History 📜
                    </h2>
                    <p className="text-orange-100 text-sm font-medium">
                        Past group recommendations saved in PostgreSQL
                    </p>
                </div>

                {loading ? (
                    <GlassCard>
                        <div className="py-12 text-center space-y-3">
                            <div className="w-10 h-10 border-4 border-orange-400 border-t-transparent rounded-full animate-spin mx-auto"></div>
                            <p className="text-slate-600 font-medium text-sm">Loading past dining sessions...</p>
                        </div>
                    </GlassCard>
                ) : history.length === 0 ? (
                    <GlassCard>
                        <div className="text-center py-10 space-y-4">
                            <span className="text-5xl block">🍽️</span>
                            <h3 className="text-xl font-bold text-slate-800">No Past Sessions Yet</h3>
                            <p className="text-slate-500 text-sm max-w-sm mx-auto">
                                Once your group completes a preference vote, your consensus dining pick and AI explanation will appear here.
                            </p>
                            <button
                                onClick={() => navigate('/')}
                                className="mt-4 bg-orange-500 hover:bg-orange-600 text-white font-bold px-6 py-2.5 rounded-xl shadow-md transition-colors text-sm"
                            >
                                Start First Session
                            </button>
                        </div>
                    </GlassCard>
                ) : (
                    <div className="space-y-4 animate-slide-up">
                        {history.map((item, idx) => (
                            <div key={idx} className="bg-white/90 backdrop-blur-md rounded-2xl p-5 border border-white/60 shadow-lg space-y-3.5 hover:shadow-xl transition-all">
                                {/* Session Top Meta */}
                                <div className="flex items-center justify-between text-xs text-slate-500 pb-2 border-b border-slate-100">
                                    <span className="font-mono bg-slate-100 text-slate-700 px-2.5 py-1 rounded-md font-semibold">
                                        Group #{item.group_id}
                                    </span>
                                    <div className="flex items-center gap-3">
                                        <span className="flex items-center gap-1">
                                            <Users size={13} className="text-orange-500" />
                                            {item.participants_count} {item.participants_count === 1 ? 'diner' : 'diners'}
                                        </span>
                                        <span className="flex items-center gap-1">
                                            <Clock size={13} className="text-slate-400" />
                                            {item.created_at}
                                        </span>
                                    </div>
                                </div>

                                {/* Winner Restaurant Info */}
                                <div className="flex items-start justify-between gap-3">
                                    <div>
                                        <div className="flex items-center gap-2">
                                            <Trophy size={16} className="text-yellow-500 shrink-0" />
                                            <h4 className="text-lg font-extrabold text-slate-800 leading-tight">
                                                {item.winner_name}
                                            </h4>
                                        </div>
                                        <div className="flex flex-wrap items-center gap-2 mt-1.5 text-xs">
                                            <span className="bg-orange-100 text-orange-800 px-2 py-0.5 rounded font-medium">
                                                {item.cuisines?.split(',')[0]}
                                            </span>
                                            <span className="bg-green-100 text-green-800 px-2 py-0.5 rounded font-semibold">
                                                ₹{item.cost} for two
                                            </span>
                                            <span className="text-slate-500 flex items-center gap-1 font-medium">
                                                <MapPin size={12} /> {item.location}
                                            </span>
                                        </div>
                                    </div>
                                    <div className="flex items-center gap-1 bg-amber-50 text-amber-800 border border-amber-200 px-2.5 py-1 rounded-lg text-xs font-bold shrink-0">
                                        <Star size={12} fill="currentColor" className="text-amber-500" />
                                        {item.rate}/5
                                    </div>
                                </div>

                                {/* Grounded AI Explanation */}
                                {item.explanation && (
                                    <div className="bg-orange-50/90 border border-orange-200/80 rounded-xl p-3 text-xs text-slate-700 leading-relaxed">
                                        <span className="font-bold text-orange-900 block mb-1">
                                            💡 Consensus Reason:
                                        </span>
                                        {item.explanation}
                                    </div>
                                )}

                                {/* Honest Trade-Off */}
                                {item.trade_off && (
                                    <div className="bg-amber-50/80 border border-amber-200/60 rounded-xl px-3 py-2 text-xs text-amber-900 flex items-start gap-2">
                                        <AlertCircle size={14} className="text-amber-600 shrink-0 mt-0.5" />
                                        <span>
                                            <strong className="font-semibold">Trade-off:</strong> {item.trade_off}
                                        </span>
                                    </div>
                                )}

                                {/* Quoted Review Snippet */}
                                {item.quoted_review_snippet && (
                                    <div className="bg-slate-50 border border-slate-200/80 rounded-xl p-3 text-xs text-slate-600 italic flex items-start gap-2">
                                        <Quote size={14} className="text-slate-400 shrink-0 mt-0.5 not-italic" />
                                        <span>"{item.quoted_review_snippet}"</span>
                                    </div>
                                )}
                            </div>
                        ))}
                    </div>
                )}
            </div>
        </Background>
    );
}
