import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useUserType } from '../contexts/UserTypeContext';
import { BookOpen, Users, GraduationCap } from 'lucide-react';
import Button from '../components/ui/Button';
import Card from '../components/ui/Card';

const translations = {
    en: {
        welcome: "Welcome to EduJagat",
        chooseRole: "Choose your role to get started",
        teacher: "I'm a Teacher",
        student: "I'm a Student",
        changeAnytime: "You can change this selection anytime from the menu",
        switchToHindi: "Switch to Hindi",
        switchToEnglish: "Switch to English",
    },
    hi: {
        welcome: "एडुजगत में आपका स्वागत है",
        chooseRole: "शुरू करने के लिए अपनी भूमिका चुनें",
        teacher: "मैं शिक्षक हूँ",
        student: "मैं छात्र हूँ",
        changeAnytime: "आप इस चयन को कभी भी मेनू से बदल सकते हैं",
        switchToHindi: "हिंदी में बदलें",
        switchToEnglish: "अंग्रेज़ी में बदलें",
    }
};

const UserTypeSelection: React.FC = () => {
    const navigate = useNavigate();
    const { selectUserType, state } = useUserType();
    const [lang, setLang] = useState<'en' | 'hi'>('en');

    const t = translations[lang];

    const handleUserTypeSelect = async (userType: 'student' | 'teacher') => {
        await selectUserType(userType);
        if (userType === 'teacher') {
            navigate('/teacher');
        } else {
            navigate('/student');
        }
    };

    return (
        <div className="min-h-screen bg-gradient-to-br from-primary-50 to-secondary-50 flex items-center justify-center py-12 px-4 sm:px-6 lg:px-8">
            <div className="max-w-md w-full space-y-8">
                <div className="text-center">
                    <div className="flex justify-center">
                        <BookOpen className="w-16 h-16 text-primary-600" />
                    </div>
                    <h2 className="mt-6 text-3xl font-bold text-gray-900">{t.welcome}</h2>
                    <p className="mt-2 text-sm text-gray-600">
                        {t.chooseRole}
                    </p>
                    <button
                        className="mt-4 px-4 py-2 rounded bg-gray-200 hover:bg-gray-300 text-sm"
                        onClick={() => setLang(lang === 'en' ? 'hi' : 'en')}
                    >
                        {lang === 'en' ? t.switchToHindi : t.switchToEnglish}
                    </button>
                </div>

                <Card className="mt-8">
                    <div className="space-y-4">
                        <Button
                            onClick={() => handleUserTypeSelect('teacher')}
                            className="w-full flex items-center justify-center space-x-3 py-4"
                            loading={state.loading}
                            variant="primary"
                        >
                            <GraduationCap className="w-6 h-6" />
                            <span className="text-lg">{t.teacher}</span>
                        </Button>

                        <Button
                            onClick={() => handleUserTypeSelect('student')}
                            className="w-full flex items-center justify-center space-x-3 py-4"
                            loading={state.loading}
                            variant="secondary"
                        >
                            <Users className="w-6 h-6" />
                            <span className="text-lg">{t.student}</span>
                        </Button>
                    </div>

                    <div className="mt-6 text-center">
                        <p className="text-xs text-gray-500">
                            {t.changeAnytime}
                        </p>
                    </div>
                </Card>
            </div>
        </div>
    );
};

export default UserTypeSelection;