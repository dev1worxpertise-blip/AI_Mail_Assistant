import React, { useState } from 'react';
import { ShieldCheck, X } from 'lucide-react';

interface ConfirmSendModalProps {
  open: boolean;
  recipient: string;
  ccList?: string[];
  subject: string;
  body: string;
  tone: string;
  provider?: string;
  sending: boolean;
  onCancel: () => void;
  onConfirm: () => Promise<void>;
}

export const ConfirmSendModal: React.FC<ConfirmSendModalProps> = ({
  open,
  recipient,
  ccList,
  subject,
  body,
  tone,
  provider,
  sending,
  onCancel,
  onConfirm,
}) => {
  const [checked, setChecked] = useState(false);

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 backdrop-blur-xs p-4">
      <div className="w-full max-w-xl rounded-2xl border border-slate-200 bg-white shadow-2xl overflow-hidden">
        <div className="flex items-center justify-between border-b border-slate-100 px-6 py-4 bg-slate-50">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-600 text-white">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <div>
              <h3 className="text-sm font-semibold text-slate-900">Explicit Send Approval Required</h3>
              <p className="text-xs text-slate-500">Human-in-the-loop safety gate • Delivery via {provider || 'mock'}</p>
            </div>
          </div>
          <button onClick={onCancel} className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-200 hover:text-slate-700">
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="p-6 space-y-4">
          <div className="grid grid-cols-[72px_1fr] gap-y-2 text-xs">
            <span className="font-medium text-slate-500">To</span>
            <span className="font-medium text-slate-900">{recipient}</span>
            {ccList && ccList.length > 0 && (
              <>
                <span className="font-medium text-slate-500">CC</span>
                <span className="font-medium text-slate-700 break-all">{ccList.join(', ')}</span>
              </>
            )}
            <span className="font-medium text-slate-500">Subject</span>
            <span className="font-medium text-slate-900">{subject}</span>
            <span className="font-medium text-slate-500">Tone</span>
            <span className="capitalize text-indigo-700 font-medium">{tone.replace(/_/g, ' ')}</span>
          </div>

          <div className="max-h-56 overflow-y-auto rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs leading-relaxed text-slate-800 whitespace-pre-wrap scrollbar-thin">
            {body}
          </div>

          <label className="flex items-start gap-2.5 rounded-xl border border-indigo-100 bg-indigo-50/60 p-3 text-xs text-slate-700 cursor-pointer">
            <input
              type="checkbox"
              checked={checked}
              onChange={(e) => setChecked(e.target.checked)}
              className="mt-0.5 h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
            />
            <span>
              I have reviewed this message and explicitly approve sending it to <strong>{recipient}</strong>. This action will be recorded in the immutable audit log.
            </span>
          </label>
        </div>

        <div className="flex items-center justify-end gap-2.5 border-t border-slate-100 bg-slate-50 px-6 py-4">
          <button
            onClick={onCancel}
            className="rounded-lg border border-slate-200 bg-white px-4 py-2 text-xs font-medium text-slate-700 hover:bg-slate-100"
          >
            Keep Editing
          </button>
          <button
            disabled={!checked || sending}
            onClick={async () => {
              await onConfirm();
              setChecked(false);
            }}
            className="rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white shadow-sm hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {sending ? 'Sending...' : 'Approve & Send Email'}
          </button>
        </div>
      </div>
    </div>
  );
};
