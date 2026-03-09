'use client';

import Link from 'next/link';
import { useAuthStore } from '@/store/auth';
import {
  Brain,
  BookOpen,
  Palette,
  Shield,
  Cpu,
  GraduationCap,
  MessageSquare,
  ArrowRight,
  Lock,
  Server,
  Zap,
  Layers,
  ChevronRight,
} from 'lucide-react';

const BRAINS = [
  {
    icon: BookOpen,
    name: 'Product Catalog',
    desc: 'Complete furniture collections, dimensions, specifications, and pricing intelligence.',
    color: 'from-amber-500/20 to-amber-600/5',
  },
  {
    icon: Palette,
    name: 'Materials & Care',
    desc: 'Fabrics, woods, leathers — sourcing details and maintenance protocols.',
    color: 'from-rose-500/20 to-rose-600/5',
  },
  {
    icon: Cpu,
    name: 'Ergonomics',
    desc: 'Comfort science, body-support data, and wellness specifications.',
    color: 'from-blue-500/20 to-blue-600/5',
  },
  {
    icon: Layers,
    name: 'Design Guidelines',
    desc: 'Style matching, space planning, color theory, and aesthetic principles.',
    color: 'from-violet-500/20 to-violet-600/5',
  },
  {
    icon: Shield,
    name: 'SOPs',
    desc: 'Standard operating procedures, quality standards, and compliance frameworks.',
    color: 'from-emerald-500/20 to-emerald-600/5',
  },
  {
    icon: GraduationCap,
    name: 'Training',
    desc: 'Product training materials, certification paths, and onboarding resources.',
    color: 'from-cyan-500/20 to-cyan-600/5',
  },
];

const FEATURES = [
  {
    icon: Lock,
    title: '100% Private',
    desc: 'All data stays on your infrastructure. Zero external API calls.',
  },
  {
    icon: Server,
    title: 'On-Premises AI',
    desc: 'Powered by local LLM — no cloud dependencies, full data sovereignty.',
  },
  {
    icon: Zap,
    title: 'Instant Answers',
    desc: 'RAG-powered retrieval with citations from your knowledge base.',
  },
];

export default function LandingPage() {
  const { isAuthenticated } = useAuthStore();
  const chatHref = '/chat';

  return (
    <div className="min-h-screen bg-charcoal-dark text-white overflow-hidden">
      {/* Nav */}
      <nav className="relative z-10 max-w-6xl mx-auto px-6 py-5 flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <div className="w-9 h-9 rounded-lg bg-gradient-to-br from-gold to-gold-dark flex items-center justify-center">
            <Brain className="w-5 h-5 text-charcoal-dark" />
          </div>
          <span className="text-lg font-semibold tracking-tight">
            Magari <span className="text-gold">AiGENT</span>
          </span>
        </div>
        <div className="flex items-center gap-3">
          <Link
            href={chatHref}
            className="flex items-center gap-2 px-4 py-2 text-sm text-gold border border-gold/30 rounded-lg hover:bg-gold/10 transition-all"
          >
            <MessageSquare className="w-4 h-4" />
            Open Chat
          </Link>
          <Link
            href="/auth/login"
            className="flex items-center gap-2 px-4 py-2 text-sm bg-gold text-charcoal-dark font-medium rounded-lg hover:bg-gold-light transition-all"
          >
            Sign In
            <ArrowRight className="w-4 h-4" />
          </Link>
        </div>
      </nav>

      {/* Hero */}
      <section className="relative max-w-6xl mx-auto px-6 pt-16 pb-24">
        {/* Background glow */}
        <div className="absolute top-0 left-1/2 -translate-x-1/2 w-[600px] h-[400px] bg-gold/5 rounded-full blur-[120px] pointer-events-none" />

        <div className="relative text-center max-w-3xl mx-auto">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full border border-gold/20 bg-gold/5 text-gold text-xs font-medium mb-8">
            <span className="w-1.5 h-1.5 rounded-full bg-gold animate-pulse" />
            Powered by 6 Intelligence Brains
          </div>

          <h1 className="text-5xl md:text-6xl lg:text-7xl font-bold tracking-tight leading-[1.1] mb-6">
            Private Intelligence
            <br />
            <span className="bg-gradient-to-r from-gold via-gold-light to-gold bg-clip-text text-transparent">
              for Design-Led
            </span>
            <br />
            Excellence
          </h1>

          <p className="text-lg md:text-xl text-white/50 max-w-2xl mx-auto mb-10 leading-relaxed">
            Your AI knowledge assistant for Magari&apos;s premium furniture collections.
            Ask questions, get cited answers — running entirely on your premises.
          </p>

          <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
            <Link
              href={chatHref}
              className="group flex items-center gap-3 px-7 py-3.5 bg-gradient-to-r from-gold to-gold-dark text-charcoal-dark font-semibold rounded-xl hover:shadow-lg hover:shadow-gold/20 transition-all"
            >
              <MessageSquare className="w-5 h-5" />
              Start a Conversation
              <ChevronRight className="w-4 h-4 group-hover:translate-x-0.5 transition-transform" />
            </Link>
            <a
              href="#brains"
              className="flex items-center gap-2 px-6 py-3.5 text-white/70 hover:text-white border border-white/10 rounded-xl hover:border-white/20 transition-all"
            >
              Explore Brains
            </a>
          </div>
        </div>

        {/* Stats */}
        <div className="relative grid grid-cols-3 gap-6 max-w-xl mx-auto mt-20">
          {[
            { value: '6', label: 'Intelligence Brains' },
            { value: '100%', label: 'On-Premises' },
            { value: '0', label: 'External API Calls' },
          ].map((stat) => (
            <div key={stat.label} className="text-center">
              <div className="text-2xl md:text-3xl font-bold text-gold">{stat.value}</div>
              <div className="text-xs text-white/40 mt-1">{stat.label}</div>
            </div>
          ))}
        </div>
      </section>

      {/* Features bar */}
      <section className="border-y border-white/5 bg-charcoal/50">
        <div className="max-w-6xl mx-auto px-6 py-12">
          <div className="grid md:grid-cols-3 gap-8">
            {FEATURES.map((feature) => {
              const Icon = feature.icon;
              return (
                <div key={feature.title} className="flex items-start gap-4">
                  <div className="flex-shrink-0 w-10 h-10 rounded-lg bg-gold/10 flex items-center justify-center">
                    <Icon className="w-5 h-5 text-gold" />
                  </div>
                  <div>
                    <h3 className="font-semibold text-sm mb-1">{feature.title}</h3>
                    <p className="text-sm text-white/40 leading-relaxed">{feature.desc}</p>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Brains */}
      <section id="brains" className="max-w-6xl mx-auto px-6 py-24">
        <div className="text-center mb-14">
          <h2 className="text-3xl md:text-4xl font-bold mb-4">
            Six Specialized <span className="text-gold">Brains</span>
          </h2>
          <p className="text-white/40 max-w-lg mx-auto">
            Each brain is a domain-specific intelligence layer trained on your proprietary knowledge base.
          </p>
        </div>

        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-5">
          {BRAINS.map((brain) => {
            const Icon = brain.icon;
            return (
              <div
                key={brain.name}
                className="group relative p-6 rounded-2xl bg-gradient-to-br from-white/[0.04] to-transparent border border-white/[0.06] hover:border-gold/20 transition-all duration-300"
              >
                <div className={`w-12 h-12 rounded-xl bg-gradient-to-br ${brain.color} flex items-center justify-center mb-4`}>
                  <Icon className="w-6 h-6 text-gold" />
                </div>
                <h3 className="text-lg font-semibold mb-2">{brain.name}</h3>
                <p className="text-sm text-white/40 leading-relaxed">{brain.desc}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* CTA */}
      <section className="max-w-6xl mx-auto px-6 pb-24">
        <div className="relative rounded-2xl border border-white/[0.06] bg-gradient-to-br from-gold/[0.04] to-transparent p-12 md:p-16 text-center overflow-hidden">
          <div className="absolute inset-0 bg-gradient-to-r from-gold/5 via-transparent to-gold/5 pointer-events-none" />
          <div className="relative">
            <h2 className="text-3xl md:text-4xl font-bold mb-4">
              Ready to explore your knowledge?
            </h2>
            <p className="text-white/40 max-w-lg mx-auto mb-8">
              Start a conversation with Magari AiGENT and get instant, cited answers from your private knowledge base.
            </p>
            <Link
              href={chatHref}
              className="inline-flex items-center gap-3 px-8 py-4 bg-gold text-charcoal-dark font-semibold rounded-xl hover:bg-gold-light hover:shadow-lg hover:shadow-gold/20 transition-all"
            >
              <MessageSquare className="w-5 h-5" />
              Launch Chat
              <ArrowRight className="w-5 h-5" />
            </Link>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-white/5 py-8">
        <div className="max-w-6xl mx-auto px-6 flex flex-col md:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <div className="w-6 h-6 rounded bg-gold/20 flex items-center justify-center">
              <Brain className="w-3.5 h-3.5 text-gold" />
            </div>
            <span className="text-sm text-white/30">Magari AiGENT v1.0</span>
          </div>
          <p className="text-xs text-white/20">
            100% Private, On-Premises AI — No Data Leaves Your Infrastructure
          </p>
        </div>
      </footer>
    </div>
  );
}
