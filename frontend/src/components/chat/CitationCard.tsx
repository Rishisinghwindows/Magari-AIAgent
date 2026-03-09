'use client';

import { useState } from 'react';
import { Citation } from '@/types';
import { FileText, ChevronDown, Image as ImageIcon } from 'lucide-react';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

interface CitationCardProps {
  citation: Citation;
  onImageClick?: (url: string, alt: string) => void;
}

export default function CitationCard({ citation, onImageClick }: CitationCardProps) {
  const [expanded, setExpanded] = useState(false);
  const imageUrls = citation.image_urls?.slice(0, 4) || [];
  const hasImages = imageUrls.length > 0;
  const relevancePercent = Math.round(citation.relevance_score * 100);

  let relevanceColor = 'bg-green-500/20 text-green-400';
  if (relevancePercent < 50) relevanceColor = 'bg-red-500/20 text-red-400';
  else if (relevancePercent < 80) relevanceColor = 'bg-amber-500/20 text-amber-400';

  // Product card — when images exist
  if (hasImages) {
    const primaryImage = `${API_URL}${imageUrls[0]}`;
    return (
      <div className="citation-card-hover flex-shrink-0 w-[280px] rounded-xl bg-white/[0.04] border border-white/[0.08] overflow-hidden">
        {/* Image area */}
        <div className="relative h-[180px] overflow-hidden group cursor-pointer">
          <img
            src={primaryImage}
            alt={citation.section_title || citation.document_title}
            className="w-full h-full object-cover transition-transform duration-300 group-hover:scale-105"
            onClick={() => onImageClick?.(primaryImage, citation.section_title || citation.document_title)}
          />
          {/* Gradient overlay */}
          <div className="absolute inset-x-0 bottom-0 h-16 bg-gradient-to-t from-black/60 to-transparent" />

          {/* Relevance badge — top right */}
          <span className={`absolute top-2 right-2 text-[10px] font-medium px-1.5 py-0.5 rounded-full ${relevanceColor}`}>
            {relevancePercent}%
          </span>

          {/* Multi-image indicator — top left */}
          {imageUrls.length > 1 && (
            <span className="absolute top-2 left-2 flex items-center gap-1 text-[10px] text-white/80 bg-black/50 backdrop-blur-sm px-1.5 py-0.5 rounded-full">
              <ImageIcon className="w-3 h-3" />
              {imageUrls.length}
            </span>
          )}
        </div>

        {/* Content */}
        <div className="p-3">
          {citation.section_title && (
            <p className="text-sm font-medium text-white truncate">{citation.section_title}</p>
          )}
          <p className="text-[11px] text-white/40 truncate mt-0.5">{citation.document_title}</p>
          {citation.page_number && (
            <span className="text-[10px] text-white/30">p. {citation.page_number}</span>
          )}

          {/* Expandable snippet */}
          <button
            onClick={() => setExpanded(!expanded)}
            className="flex items-center gap-1 mt-2 text-[11px] text-gold/70 hover:text-gold transition-colors"
          >
            <ChevronDown className={`w-3 h-3 transition-transform duration-200 ${expanded ? 'rotate-180' : ''}`} />
            {expanded ? 'Hide details' : 'View details'}
          </button>
          {expanded && (
            <p className="mt-2 text-[11px] text-white/50 leading-relaxed">
              {citation.content_snippet}
            </p>
          )}
        </div>
      </div>
    );
  }

  // Compact card — no images
  return (
    <div className="citation-card-hover flex-shrink-0 w-[220px] rounded-xl bg-white/[0.04] border border-white/[0.08] p-3">
      <div className="flex items-start gap-2.5">
        <div className="w-8 h-8 rounded-lg bg-gold/10 flex items-center justify-center flex-shrink-0">
          <FileText className="w-4 h-4 text-gold" />
        </div>
        <div className="min-w-0 flex-1">
          <p className="text-xs font-medium text-white truncate">
            {citation.section_title || citation.document_title}
          </p>
          <div className="flex items-center gap-2 mt-0.5">
            {citation.page_number && (
              <span className="text-[10px] text-white/30">p. {citation.page_number}</span>
            )}
            <span className={`text-[10px] font-medium px-1.5 py-0.5 rounded-full ${relevanceColor}`}>
              {relevancePercent}%
            </span>
          </div>
        </div>
      </div>

      {/* Expandable snippet */}
      <button
        onClick={() => setExpanded(!expanded)}
        className="flex items-center gap-1 mt-2.5 text-[11px] text-gold/70 hover:text-gold transition-colors"
      >
        <ChevronDown className={`w-3 h-3 transition-transform duration-200 ${expanded ? 'rotate-180' : ''}`} />
        {expanded ? 'Hide details' : 'View details'}
      </button>
      {expanded && (
        <p className="mt-2 text-[11px] text-white/50 leading-relaxed">
          {citation.content_snippet}
        </p>
      )}
    </div>
  );
}
