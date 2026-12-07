import React from 'react';
import { Landmark, ShieldCheck } from 'lucide-react';
import { useLanguage } from '../context/LanguageContext';
import { DocumentLibrary } from '../components/DocumentLibrary';

/** Head office registers (cheque, inward, meeting, asset, dead-stock, maintenance, awards): Super Admin only. */
export const HeadOfficeRegisters: React.FC = () => {
  const { tr } = useLanguage();
  return (
    <div className="p-6 space-y-6 bg-slate-50 text-slate-900 min-h-[calc(100vh-61px)] font-sans">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-200 pb-5">
        <div>
          <div className="text-xs font-semibold text-amber-700 flex items-center gap-1.5">
            <ShieldCheck className="w-3.5 h-3.5" />
            <span>{tr('Super Admin only', 'फक्त मुख्य प्रशासक')}</span>
          </div>
          <h1 className="text-2xl font-extrabold tracking-tight text-slate-900 mt-0.5 flex items-center gap-2">
            <Landmark className="w-6 h-6 text-[#023b77]" />
            {tr('Head Office Registers', 'मुख्य कार्यालय रजिस्टर')}
          </h1>
          <p className="text-xs text-slate-500 mt-1">
            {tr(
              'Scanned registers of Prabha Hira Pratishthan head office. Only a signed-in Super Admin can list or open them.',
              'प्रभा हिरा प्रतिष्ठान मुख्य कार्यालयाचे स्कॅन केलेले रजिस्टर. फक्त साइन इन केलेले मुख्य प्रशासक ते पाहू किंवा उघडू शकतात.',
            )}
          </p>
        </div>
      </div>
      <DocumentLibrary
        sections={[
          {
            section: 'head_office',
            title: { en: 'Registers', mr: 'रजिस्टर' },
            note: {
              en: 'Large scans download in parts; a 15 MB register can take a little while.',
              mr: 'मोठे स्कॅन भागांमध्ये डाउनलोड होतात; १५ MB च्या रजिस्टरला थोडा वेळ लागू शकतो.',
            },
          },
        ]}
      />
    </div>
  );
};
