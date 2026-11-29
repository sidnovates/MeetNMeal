import { useEffect, useState } from 'react';
import { api } from '../services/api';
import { useAppContext } from '../App';
import { MapPin, Star, Trophy, RotateCcw, Loader2, Quote, AlertCircle, CheckCircle2, History as HistoryIcon, Users } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { toast } from 'react-hot-toast';
import Background from "../components/Background";
import GlassCard from "../components/GlassCard";
import PrimaryButton from "../components/PrimaryButton";
import { wsService } from '../services/websocket';

export default function Results() {
    const { session, setSession } = useAppContext();
    const navigate = useNavigate();
    const [results, setResults] = useState([]);
    const [loading, setLoading] = useState(true);
    const [isEnding, setIsEnding] = useState(false);

    useEffect(() => {
        const fetchResults = async () => {
            try {
                const data = await api.getResults(session.groupId);
                setResults(data.restaurants || []);
            } catch (err) {
                console.error(err);
            } finally {
                setLoading(false);
            }
        };
        fetchResults();
    }, [session.groupId]);

    const handleStartNewSession = async () => {
        if (isEnding) return;
        setIsEnding(true);
        try {
            await api.closeGroup(session.groupId);
            // Immediately exit for the user who clicked
            setSession({ groupId: null, userId: null });
            navigate('/');
            toast.success("Session ended");
        } catch (err) {
            console.error(err);
            toast.error("Failed to close session");
            setIsEnding(false);
        }
    };

    const handleLeaveLocally = () => {
        setSession({ groupId: null, userId: null });
        navigate('/');
    };

    if (loading) {
        return (
            <Background>
                <div className="flex flex-col items-center gap-4 animate-pulse">
                    <span className="text-6xl">🍳</span>
                    <h2 className="text-2xl font-bold text-white">Cooking up results...</h2>
                </div>
            </Background>
        );
    }

    return (
        <Background>
            <div className="w-full max-w-2xl space-y-6 pb-20 relative">
                <div className="flex items-center justify-between animate-slide-up">
                    <button
                        onClick={() => navigate('/history')}
                        className="flex items-center gap-1.5 text-white/90 hover:text-white bg-white/10 hover:bg-white/20 px-3.5 py-1.5 rounded-xl backdrop-blur-md transition-all text-xs font-semibold border border-white/20 shadow-sm"
                    >
                        <HistoryIcon size={14} /> Past Sessions History
                    </button>
                    {session.groupId && (
                        <span className="font-mono text-xs text-orange-100 bg-black/20 px-2.5 py-1 rounded-lg backdrop-blur-sm">
                            Group #{session.groupId}
                        </span>
                    )}
                </div>

                {results.length === 0 ? (
                    <GlassCard>
                        <div className="text-center py-8">
                            <h2 className="text-2xl font-bold text-secondary">No Matches Found 😢</h2>
                            <p className="text-textMuted mt-2">Try being less picky next time!</p>
                            <button onClick={handleLeaveLocally} className="mt-6 text-orange-500 font-bold hover:underline">Start Over</button>
                        </div>
                    </GlassCard>
                ) : (
                    <>
                        <div className="text-center space-y-2 animate-slide-up">
                            <h2 className="text-4xl font-extrabold text-white drop-shadow-md">It's a Match! 🎉</h2>
                            <p className="text-orange-100 font-medium">Top consensus recommendation for your group</p>
                        </div>

                        {/* Winner Card */}
                        <div className="relative animate-slide-up delay-100 transform hover:scale-[1.01] transition-transform duration-300">
                            <div className="absolute -inset-1 bg-gradient-to-r from-yellow-300 via-orange-400 to-red-400 rounded-[2.5rem] blur opacity-75 animate-pulse"></div>
                            <GlassCard>
                                <div className="absolute top-0 right-0 bg-yellow-400 text-yellow-900 px-4 py-1 rounded-bl-2xl rounded-tr-2xl font-black text-sm shadow-sm flex items-center gap-1">
                                    <Trophy size={14} /> WINNER
                                </div>

                                <div className="flex flex-col md:flex-row gap-6 items-center">
                                    <div className="w-20 h-20 bg-orange-100 rounded-full flex items-center justify-center text-4xl shrink-0 border-4 border-white shadow-inner">
                                        🍽️
                                    </div>
                                    <div className="flex-1 text-center md:text-left space-y-2.5 w-full">
                                        <h3 className="text-3xl font-extrabold text-slate-800 leading-tight">{results[0].name}</h3>
                                        <div className="flex flex-wrap gap-2 justify-center md:justify-start">
                                            <span className="badge bg-orange-100 text-orange-700 px-3 py-1 rounded-lg text-xs font-bold uppercase">{results[0].cuisines?.split(',')[0]}</span>
                                            <span className="badge bg-green-100 text-green-700 px-3 py-1 rounded-lg text-xs font-bold uppercase">₹{results[0].cost}</span>
                                            {results[0].distance_km !== undefined && (
                                                <span className="badge bg-blue-100 text-blue-700 px-3 py-1 rounded-lg text-xs font-bold uppercase">{results[0].distance_km} km</span>
                                            )}
                                        </div>
                                        <div className="flex items-center justify-center md:justify-start gap-4 text-slate-500 text-sm font-medium pt-1">
                                            <span className="flex items-center gap-1"><MapPin size={16} /> {results[0].location}</span>
                                            <span className="flex items-center gap-1 text-orange-500 font-bold"><Star size={16} fill="currentColor" /> {results[0].rate}/5</span>
                                        </div>

                                        {/* Day 6 Grounded Consensus Explanation */}
                                        {results[0].explanation && (
                                            <div className="text-xs text-slate-700 bg-orange-50/90 p-3 rounded-xl border border-orange-200/70 mt-2 font-medium text-left leading-relaxed">
                                                <span className="font-bold text-orange-900 block mb-1">💡 Consensus Decision:</span>
                                                {results[0].explanation}
                                            </div>
                                        )}

                                        {/* Day 6 "Why this fits" Per Member */}
                                        {results[0].why_this_fits_per_member && results[0].why_this_fits_per_member.length > 0 && (
                                            <div className="space-y-1.5 mt-2 text-left">
                                                <span className="text-xs font-bold text-slate-700 flex items-center gap-1">
                                                    <Users size={12} className="text-orange-500" /> Why This Fits Each Member:
                                                </span>
                                                {results[0].why_this_fits_per_member.map((fit, idx) => (
                                                    <div key={idx} className="bg-white/80 p-2.5 rounded-lg border border-slate-200/70 text-xs text-slate-700 space-y-1">
                                                        <div className="flex items-center justify-between">
                                                            <strong className="text-slate-900">{fit.member_name}</strong>
                                                            {fit.travel_distance_km && (
                                                                <span className="text-[11px] text-blue-600 bg-blue-50 px-2 py-0.5 rounded font-mono">
                                                                    {fit.travel_distance_km} km away
                                                                </span>
                                                            )}
                                                        </div>
                                                        <p className="text-slate-600">{fit.fit_reason}</p>
                                                        {fit.dish_matches && fit.dish_matches.length > 0 && (
                                                            <div className="text-[11px] text-emerald-700 flex items-center gap-1">
                                                                <CheckCircle2 size={11} /> Matched cravings: {fit.dish_matches.join(', ')}
                                                            </div>
                                                        )}
                                                    </div>
                                                ))}
                                            </div>
                                        )}

                                        {/* Day 6 Honest Trade-Off Badge */}
                                        {results[0].trade_off && (
                                            <div className="text-xs text-amber-900 bg-amber-50/95 p-2.5 rounded-xl border border-amber-200/80 mt-2 font-medium text-left flex items-start gap-1.5">
                                                <AlertCircle size={14} className="text-amber-600 shrink-0 mt-0.5" />
                                                <span><strong className="font-semibold">Trade-off:</strong> {results[0].trade_off}</span>
                                            </div>
                                        )}

                                        {/* Day 7 Quoted Review Snippet */}
                                        {results[0].quoted_review_snippet && (
                                            <div className="text-xs text-slate-600 bg-slate-50/95 p-3 rounded-xl border border-slate-200/80 mt-2 text-left flex items-start gap-2 italic">
                                                <Quote size={14} className="text-slate-400 shrink-0 mt-0.5 not-italic" />
                                                <div>
                                                    <span>"{results[0].quoted_review_snippet}"</span>
                                                    {results[0].cited_chunk_ids && results[0].cited_chunk_ids.length > 0 && (
                                                        <span className="ml-2 not-italic inline-flex items-center gap-1 text-[10px] bg-emerald-50 text-emerald-700 border border-emerald-200 px-2 py-0.5 rounded-full font-semibold">
                                                            ✓ Verified Review
                                                        </span>
                                                    )}
                                                </div>
                                            </div>
                                        )}

                                        {/* Dietary Evidence */}
                                        {results[0].dietary_evidence && (
                                            <p className="text-xs text-emerald-800 bg-emerald-50/95 p-2.5 rounded-xl border border-emerald-200/80 mt-2 font-medium text-left">
                                                {results[0].dietary_evidence}
                                            </p>
                                        )}
                                    </div>
                                </div>
                            </GlassCard>
                        </div>

                        {/* Recommended List */}
                        <div className="space-y-3">
                            <h3 className="text-white font-bold uppercase tracking-wider text-sm pl-4 opacity-80">Top Recommendations</h3>
                            {results.slice(1, 10).map((r, i) => (
                                <div key={i} className="bg-white/60 backdrop-blur-md border border-white/50 p-4 rounded-2xl flex flex-col gap-2 hover:bg-white/80 transition-all cursor-pointer shadow-sm">
                                    <div className="flex items-center gap-4">
                                        <div className="w-10 h-10 bg-white/70 rounded-full flex items-center justify-center font-bold text-slate-600 shrink-0">#{i + 2}</div>
                                        <div className="flex-1 min-w-0">
                                            <div className="font-bold text-slate-800 truncate">{r.name}</div>
                                            <div className="text-xs text-slate-600 truncate">{r.cuisines}</div>
                                            <div className="text-xs text-slate-500 flex items-center gap-2 mt-1">
                                                <span className="flex items-center gap-1"><MapPin size={12} /> {r.location} {r.distance_km !== undefined ? `(${r.distance_km} km)` : ''}</span>
                                                {r.rate && <span className="flex items-center gap-1 text-orange-600 font-bold"><Star size={12} fill="currentColor" /> {r.rate}</span>}
                                            </div>
                                        </div>
                                        <div className="font-mono font-bold text-slate-700 text-sm whitespace-nowrap">₹{r.cost}</div>
                                    </div>

                                    {/* Inline Explanation snippet for runner up */}
                                    {r.explanation && (
                                        <div className="text-xs text-slate-600 bg-orange-50/70 px-3 py-1.5 rounded-lg border border-orange-200/50">
                                            💡 {r.explanation}
                                        </div>
                                    )}

                                    {/* Trade off for runner up if available */}
                                    {r.trade_off && (
                                        <div className="text-[11px] text-amber-800 bg-amber-50/70 px-2.5 py-1 rounded-md border border-amber-200/40">
                                            ⚖️ <strong>Trade-off:</strong> {r.trade_off}
                                        </div>
                                    )}

                                    {/* Quoted review snippet for runner up */}
                                    {r.quoted_review_snippet && (
                                        <div className="text-[11px] text-slate-500 italic bg-white/70 px-2.5 py-1 rounded-md border border-slate-200/40 truncate">
                                            "{r.quoted_review_snippet}"
                                        </div>
                                    )}
                                </div>
                            ))}
                        </div>
                    </>
                )}

                <PrimaryButton onClick={handleStartNewSession} disabled={isEnding}>
                    {isEnding ? (
                        <>Ending Session... <Loader2 size={18} className="inline ml-2 animate-spin" /></>
                    ) : (
                        <>End Session <RotateCcw size={18} className="inline ml-2" /></>
                    )}
                </PrimaryButton>

            </div>
        </Background>
    );
}
