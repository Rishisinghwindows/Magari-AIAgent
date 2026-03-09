'use client';

import { useState, useEffect } from 'react';
import { analyticsApi } from '@/lib/api';
import { Loader2, TrendingUp, Brain, Clock, Star } from 'lucide-react';

export default function AnalyticsPage() {
  const [usage, setUsage] = useState<any>(null);
  const [quality, setQuality] = useState<any>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [usageRes, qualityRes] = await Promise.all([
          analyticsApi.usage(30),
          analyticsApi.quality(30),
        ]);
        setUsage(usageRes.data);
        setQuality(qualityRes.data);
      } catch (error) {
        console.error('Failed to fetch analytics:', error);
      } finally {
        setIsLoading(false);
      }
    };
    fetchData();
  }, []);

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-full">
        <Loader2 className="w-8 h-8 animate-spin text-gold" />
      </div>
    );
  }

  return (
    <div className="p-6 space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Analytics</h1>
        <p className="text-muted-foreground mt-1">Knowledge base usage and quality metrics (last 30 days)</p>
      </div>

      {/* Summary cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="magari-card p-5">
          <div className="flex items-center gap-3 mb-3">
            <div className="w-10 h-10 rounded-lg bg-gold/10 flex items-center justify-center">
              <TrendingUp className="w-5 h-5 text-gold" />
            </div>
            <span className="text-sm text-muted-foreground">Total Queries</span>
          </div>
          <p className="text-3xl font-bold">{usage?.total_queries || 0}</p>
        </div>

        <div className="magari-card p-5">
          <div className="flex items-center gap-3 mb-3">
            <div className="w-10 h-10 rounded-lg bg-blue-500/10 flex items-center justify-center">
              <Clock className="w-5 h-5 text-blue-500" />
            </div>
            <span className="text-sm text-muted-foreground">Avg Response Time</span>
          </div>
          <p className="text-3xl font-bold">
            {usage?.avg_response_time_ms ? `${Math.round(usage.avg_response_time_ms)}ms` : '-'}
          </p>
        </div>

        <div className="magari-card p-5">
          <div className="flex items-center gap-3 mb-3">
            <div className="w-10 h-10 rounded-lg bg-green-500/10 flex items-center justify-center">
              <Brain className="w-5 h-5 text-green-500" />
            </div>
            <span className="text-sm text-muted-foreground">Avg Confidence</span>
          </div>
          <p className="text-3xl font-bold">
            {usage?.avg_confidence ? `${(usage.avg_confidence * 100).toFixed(0)}%` : '-'}
          </p>
        </div>

        <div className="magari-card p-5">
          <div className="flex items-center gap-3 mb-3">
            <div className="w-10 h-10 rounded-lg bg-amber-500/10 flex items-center justify-center">
              <Star className="w-5 h-5 text-amber-500" />
            </div>
            <span className="text-sm text-muted-foreground">User Rating</span>
          </div>
          <p className="text-3xl font-bold">
            {quality?.user_ratings?.average ? `${quality.user_ratings.average}/5` : '-'}
          </p>
        </div>
      </div>

      {/* Brain usage */}
      {usage?.brain_usage && usage.brain_usage.length > 0 && (
        <div className="magari-card p-5">
          <h3 className="font-semibold mb-4">Brain Usage</h3>
          <div className="space-y-3">
            {usage.brain_usage.map((item: any) => (
              <div key={item.brain} className="flex items-center gap-4">
                <span className="text-sm w-24 capitalize">{item.brain}</span>
                <div className="flex-1 h-3 bg-muted rounded-full overflow-hidden">
                  <div
                    className="h-full bg-gold rounded-full"
                    style={{
                      width: `${Math.min(100, (item.count / usage.total_queries) * 100)}%`,
                    }}
                  />
                </div>
                <span className="text-sm text-muted-foreground w-12 text-right">{item.count}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Confidence distribution */}
      {quality?.confidence_distribution && (
        <div className="magari-card p-5">
          <h3 className="font-semibold mb-4">Response Confidence Distribution</h3>
          <div className="flex gap-4">
            <div className="flex-1 text-center p-4 rounded-lg bg-green-500/5">
              <p className="text-2xl font-bold text-green-500">{quality.confidence_distribution.high}</p>
              <p className="text-xs text-muted-foreground mt-1">High (&gt;80%)</p>
            </div>
            <div className="flex-1 text-center p-4 rounded-lg bg-amber-500/5">
              <p className="text-2xl font-bold text-amber-500">{quality.confidence_distribution.medium}</p>
              <p className="text-xs text-muted-foreground mt-1">Medium (50-80%)</p>
            </div>
            <div className="flex-1 text-center p-4 rounded-lg bg-red-500/5">
              <p className="text-2xl font-bold text-red-500">{quality.confidence_distribution.low}</p>
              <p className="text-xs text-muted-foreground mt-1">Low (&lt;50%)</p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
