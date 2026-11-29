import { useState, useEffect } from 'react';
import toast from 'react-hot-toast';
import { useNavigate } from 'react-router-dom';
import { useAppContext } from '../App';
import { wsService } from '../services/websocket';
import { api } from '../services/api';
import Background from "../components/Background";
import GlassCard from "../components/GlassCard";
import PrimaryButton from "../components/PrimaryButton";

const QUICK_SUGGESTIONS = [
    { label: "🍗 Chicken wings & BBQ <₹800", text: "Chicken wings with bbq sauce under 800" },
    { label: "🌱 Veg cafe noodles <₹600", text: "Vegetarian, quiet cafe, craving noodles under ₹600" },
    { label: "🥘 Butter chicken & biryani <₹900", text: "Cozy North Indian dinner, craving butter chicken and biryani under ₹900" },
    { label: "🍕 Italian rooftop & pizza <₹1200", text: "Romantic Italian rooftop with pizza and pasta, budget ₹1200" },
    { label: "☕ Cozy cafe & dessert <₹500", text: "Casual cozy cafe for coffee, cheesecake and desserts under 500" },
];

export default function Preferences() {
    const { session } = useAppContext();
    const navigate = useNavigate();

    // UI State
    const [rawText, setRawText] = useState("");
    const [readyCount, setReadyCount] = useState(0);
    const [joinedCount, setJoinedCount] = useState(0);
    const [isSubmitted, setIsSubmitted] = useState(false);
    const [isComputed, setIsComputed] = useState(false);

    // Initial Status Check & WebSocket
    useEffect(() => {
        const fetchStatus = async () => {
            try {
                const status = await api.getGroupStatus(session.groupId);
                setReadyCount(status.ready_count);
                setJoinedCount(status.total);

                // Listen for updates
                const unsubReady = wsService.on('USER_READY', (data) => {
                    setReadyCount(data.ready_count);
                });

                const unsubJoined = wsService.on('USER_JOINED', (data) => {
                    setJoinedCount(data.joined_count);
                    setReadyCount(data.ready_count);
                });

                const unsubComputed = wsService.on('RESULT_COMPUTED', () => {
                    navigate('/results');
                });

                // If backend sent session expired
                const unsubExpired = wsService.on('SESSION_EXPIRED', () => {
                    toast.error("Session Expired!");
                    navigate('/');
                });

                return () => {
                    unsubReady && unsubReady();
                    unsubJoined && unsubJoined();
                    unsubComputed && unsubComputed();
                    unsubExpired && unsubExpired();
                };
            } catch (err) {
                console.error("Status fetch error:", err);
            }
        };
        fetchStatus();
    }, [session.groupId, navigate]);

    const handleSubmit = async () => {
        if (!rawText.trim()) {
            toast.error("Please describe what you are craving!");
            return;
        }

        try {
            setIsSubmitted(true);

            const payload = {
                raw_text: rawText.trim(),
                cuisines: [],
                rest_type: [],
                dish_pref: [],
                location: "Koramangala",
            };

            await api.submitPreferences(session.groupId, session.userId, payload);
            toast.success("Preferences locked in!");
        } catch (err) {
            console.error(err);
            setIsSubmitted(false);
            const msg = err.response?.data?.detail || "Failed to submit preferences";
            toast.error(msg);
        }
    };

    const handleCompute = async () => {
        try {
            setIsComputed(true);
            await api.computeGroup(session.groupId);
            navigate('/results');
        } catch (err) {
            setIsComputed(false);
            const msg = err.response?.data?.detail || err.message || "Failed to compute recommendations";
            toast.error(msg);
        }
    };

    const allReady = joinedCount > 0 && readyCount >= joinedCount;

    return (
        <Background>
            <div className="w-full max-w-4xl grid md:grid-cols-[1fr_320px] gap-8 items-start">

                {/* Left: AI Craving Form */}
                <GlassCard className="max-w-full">
                    <div className="space-y-8">
                        <div>
                            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-orange-100 text-orange-700 text-xs font-bold uppercase tracking-wider mb-3 border border-orange-200">
                                <span>✨ Natural Language AI</span>
                            </div>
                            <h2 className="text-3xl font-extrabold text-slate-800 tracking-tight">
                                What are you craving? 😋
                            </h2>
                            <p className="text-slate-500 text-sm mt-1">
                                Tell us anything: your dietary needs, favorite dishes, vibe, or budget. Our AI understands it all.
                            </p>
                        </div>

                        {/* AI Input Area */}
                        <div className="bg-gradient-to-br from-orange-50/80 via-white to-amber-50/60 p-6 rounded-2xl border border-orange-200/80 shadow-sm space-y-4">
                            <div className="flex items-center justify-between">
                                <label className="text-xs font-bold text-slate-600 uppercase tracking-wider">
                                    Your Food Craving & Budget
                                </label>
                                <span className="text-[11px] text-orange-600 font-semibold bg-orange-100/80 px-2 py-0.5 rounded-md">
                                    AI-Powered Matcher
                                </span>
                            </div>

                            <textarea
                                rows={4}
                                placeholder="e.g. Chicken wings with bbq sauce under 800&#10;or: Vegetarian, cozy cafe with noodles under ₹600, avoid seafood..."
                                value={rawText}
                                onChange={(e) => setRawText(e.target.value)}
                                disabled={isSubmitted}
                                className="w-full px-4 py-3.5 rounded-xl border border-orange-200/90 bg-white focus:bg-white focus:border-orange-500 focus:ring-4 focus:ring-orange-100 outline-none transition-all placeholder:text-slate-400 text-slate-800 text-base font-medium resize-none shadow-inner"
                            />

                            {/* Quick Suggestion Chips */}
                            <div className="space-y-2 pt-1">
                                <span className="text-xs font-semibold text-slate-500 block">
                                    Try a quick idea:
                                </span>
                                <div className="flex flex-wrap gap-2">
                                    {QUICK_SUGGESTIONS.map((item, idx) => (
                                        <button
                                            key={idx}
                                            type="button"
                                            disabled={isSubmitted}
                                            onClick={() => setRawText(item.text)}
                                            className="text-xs font-medium bg-white hover:bg-orange-50 text-slate-700 hover:text-orange-700 px-3 py-1.5 rounded-lg border border-slate-200 hover:border-orange-300 transition-all shadow-2xs hover:shadow-xs active:scale-95 disabled:opacity-50"
                                        >
                                            {item.label}
                                        </button>
                                    ))}
                                </div>
                            </div>
                        </div>

                        {/* Submit Action */}
                        <div className="pt-2">
                            {!isSubmitted ? (
                                <PrimaryButton onClick={handleSubmit} className="w-full py-4 text-lg font-bold shadow-lg shadow-orange-500/20">
                                    Lock In Choices 🔒
                                </PrimaryButton>
                            ) : (
                                <div className="w-full text-center bg-green-50 text-green-700 py-3.5 rounded-xl font-bold border border-green-200 flex items-center justify-center gap-2 shadow-sm">
                                    <span className="w-2.5 h-2.5 rounded-full bg-green-500 animate-ping" />
                                    ✓ Choices Locked! Waiting for group consensus...
                                </div>
                            )}
                        </div>
                    </div>
                </GlassCard>

                {/* Right: Group Status Panel */}
                <div className="space-y-6 sticky top-6">
                    <GlassCard>
                        <div className="text-center space-y-6">
                            <div className="bg-gradient-to-r from-orange-100 to-amber-100 text-orange-800 font-mono font-bold text-lg py-2.5 px-3 rounded-xl border border-orange-200/90 shadow-2xs">
                                Room: <span className="tracking-wider">{session.groupId}</span>
                            </div>

                            <div className="grid grid-cols-2 gap-4">
                                <div className="p-3 rounded-xl bg-slate-50 border border-slate-100">
                                    <div className="text-3xl font-extrabold text-slate-800">{joinedCount || 0}</div>
                                    <div className="text-[10px] font-bold text-slate-400 uppercase tracking-widest mt-1">Joined</div>
                                </div>
                                <div className="p-3 rounded-xl bg-orange-50 border border-orange-100">
                                    <div className="text-3xl font-extrabold text-orange-600">{readyCount || 0}</div>
                                    <div className="text-[10px] font-bold text-orange-400 uppercase tracking-widest mt-1">Ready</div>
                                </div>
                            </div>

                            <div className="h-px bg-slate-100 w-full" />

                            {isSubmitted && (
                                <div className="space-y-3">
                                    {!allReady && (
                                        <p className="text-xs text-amber-700 bg-amber-50 p-2.5 rounded-lg border border-amber-200">
                                            ⏳ Waiting for all {joinedCount} members to lock in before computing!
                                        </p>
                                    )}
                                    <button
                                        onClick={handleCompute}
                                        disabled={isComputed || !allReady}
                                        className={`w-full py-3.5 rounded-xl font-bold shadow-md transition-all flex items-center justify-center gap-2 ${
                                            allReady
                                                ? 'bg-slate-900 hover:bg-slate-800 text-white shadow-slate-900/20 cursor-pointer hover:scale-[1.02]'
                                                : 'bg-slate-200 text-slate-400 cursor-not-allowed shadow-none'
                                        }`}
                                    >
                                        {isComputed ? 'Computing Consensus...' : 'Reveal Results ✨'}
                                    </button>
                                </div>
                            )}
                        </div>
                    </GlassCard>
                </div>

            </div>
        </Background>
    );
}
