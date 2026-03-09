'use client';

import * as Dialog from '@radix-ui/react-dialog';
import { X, ExternalLink } from 'lucide-react';

interface ImageLightboxProps {
  image: { url: string; alt: string } | null;
  onClose: () => void;
}

export default function ImageLightbox({ image, onClose }: ImageLightboxProps) {
  return (
    <Dialog.Root open={!!image} onOpenChange={(open) => !open && onClose()}>
      <Dialog.Portal>
        <Dialog.Overlay className="lightbox-overlay fixed inset-0 z-50 bg-black/80 backdrop-blur-sm" />
        <Dialog.Content className="lightbox-content fixed inset-0 z-50 flex items-center justify-center p-4 md:p-8">
          <div className="relative max-w-4xl w-full flex flex-col items-center">
            {/* Close button */}
            <Dialog.Close asChild>
              <button className="absolute -top-2 right-0 md:-right-2 z-10 w-10 h-10 rounded-full bg-white/10 backdrop-blur-sm border border-white/20 flex items-center justify-center text-white/70 hover:text-white hover:bg-white/20 transition-all">
                <X className="w-5 h-5" />
              </button>
            </Dialog.Close>

            {/* Image */}
            {image && (
              <>
                <img
                  src={image.url}
                  alt={image.alt}
                  className="max-h-[80vh] max-w-full object-contain rounded-lg"
                />
                {/* Caption */}
                <div className="mt-4 flex items-center gap-3">
                  <span className="text-sm text-white/60">{image.alt}</span>
                  <a
                    href={image.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex items-center gap-1.5 text-xs text-gold hover:text-gold-light transition-colors"
                  >
                    <ExternalLink className="w-3.5 h-3.5" />
                    Open original
                  </a>
                </div>
              </>
            )}
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
