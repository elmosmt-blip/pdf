import React, { useEffect, useRef } from 'react';
import { Maximize2, X } from 'lucide-react';

/**
 * Compact Picture-in-Picture floating video player anchored to the bottom-right corner.
 * Lets engineers orbit the full-width 3D Studio while keeping the hardware video running
 * without crushing or breaking the 3D viewport controls.
 */
export default function FloatingCasePip({
  caseItem,
  initialTimeSec = 0,
  onExpandToVideoLab,
  onClose,
}) {
  const videoRef = useRef(null);

  useEffect(() => {
    const vid = videoRef.current;
    if (!vid || !initialTimeSec) return;
    const seek = () => {
      try {
        vid.currentTime = initialTimeSec;
        vid.play().catch(() => {});
      } catch {
        // ignore
      }
    };
    if (vid.readyState >= 1) seek();
    else {
      vid.addEventListener('loadedmetadata', seek, { once: true });
    }
  }, [caseItem?.id, initialTimeSec]);

  if (!caseItem || (!caseItem.localVideoUrl && !caseItem.drivePreviewUrl)) return null;

  return (
    <div className="no-print fixed bottom-10 right-4 z-[75] w-[225px] rounded-xl bg-[#0b1119] border border-[#53d1cc]/55 shadow-[0_20px_50px_rgba(0,0,0,0.75)] overflow-hidden flex flex-col">
      <div className="px-2.5 py-1.5 bg-[#0e1622] border-b border-[rgba(146,165,185,0.2)] flex items-center justify-between gap-1.5">
        <span className="font-mono text-[10px] font-bold text-[#ddbb83] truncate">
          {caseItem.caseCode} · PiP
        </span>
        <div className="flex items-center gap-1 shrink-0">
          <button
            type="button"
            onClick={onExpandToVideoLab}
            className="p-1 rounded text-slate-400 hover:text-[#53d1cc] hover:bg-white/[0.06] transition cursor-pointer"
            title="Expand back to full Video Lab"
          >
            <Maximize2 className="w-3 h-3" />
          </button>
          <button
            type="button"
            onClick={onClose}
            className="p-1 rounded text-slate-400 hover:text-white hover:bg-white/[0.06] transition cursor-pointer"
            title="Close PiP video"
          >
            <X className="w-3 h-3" />
          </button>
        </div>
      </div>

      <div className="aspect-[9/16] w-full bg-black">
        {caseItem.localVideoUrl ? (
          <video
            ref={videoRef}
            src={caseItem.localVideoUrl}
            controls
            playsInline
            className="w-full h-full object-contain bg-black"
          />
        ) : (
          <iframe
            src={caseItem.drivePreviewUrl}
            title={caseItem.title}
            allow="autoplay; fullscreen"
            className="w-full h-full border-0 bg-black"
          />
        )}
      </div>
    </div>
  );
}
