import React, { createContext, useContext, useReducer, ReactNode } from 'react';
import { API_ENDPOINTS } from '../config/api';

export type UserType = 'student' | 'teacher' | null;

interface UserTypeState {
    userType: UserType;
    loading: boolean;
}

type UserTypeAction =
    | { type: 'SELECT_USER_TYPE'; payload: UserType }
    | { type: 'SET_LOADING'; payload: boolean }
    | { type: 'CLEAR_SELECTION' };

const initialState: UserTypeState = {
    userType: null,
    loading: false,
};

function userTypeReducer(state: UserTypeState, action: UserTypeAction): UserTypeState {
    switch (action.type) {
        case 'SELECT_USER_TYPE':
            return {
                ...state,
                userType: action.payload,
                loading: false,
            };
        case 'SET_LOADING':
            return {
                ...state,
                loading: action.payload,
            };
        case 'CLEAR_SELECTION':
            return {
                ...state,
                userType: null,
                loading: false,
            };
        default:
            return state;
    }
}

interface UserTypeContextType {
    state: UserTypeState;
    selectUserType: (userType: UserType) => Promise<void>;
    clearSelection: () => void;
}

const UserTypeContext = createContext<UserTypeContextType | undefined>(undefined);

export function UserTypeProvider({ children }: { children: ReactNode }) {
    const [state, dispatch] = useReducer(userTypeReducer, initialState);

    const selectUserType = async (userType: UserType) => {
        if (!userType) return;

        dispatch({ type: 'SET_LOADING', payload: true });

        try {
            const response = await fetch(API_ENDPOINTS.selectUserType, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ user_type: userType }),
            });

            if (response.ok) {
                dispatch({ type: 'SELECT_USER_TYPE', payload: userType });
                // Store selection in localStorage for persistence
                localStorage.setItem('userType', userType);
            } else {
                throw new Error('Failed to select user type');
            }
        } catch (error) {
            console.error('Error selecting user type:', error);
            dispatch({ type: 'SET_LOADING', payload: false });
        }
    };

    const clearSelection = async () => {
        try {
            // Call backend logout endpoint
            await fetch(API_ENDPOINTS.logout, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
            });
        } catch (error) {
            console.error('Error during logout:', error);
            // Continue with client-side logout even if backend call fails
        }

        // Clear client-side state
        dispatch({ type: 'CLEAR_SELECTION' });
        localStorage.removeItem('userType');

        // Clear any other stored user data
        localStorage.removeItem('currentUserId');
        localStorage.removeItem('userSession');

        // Clear session storage as well
        sessionStorage.clear();
    };

    // Check for stored user type on mount
    React.useEffect(() => {
        const storedUserType = localStorage.getItem('userType') as UserType;
        if (storedUserType) {
            dispatch({ type: 'SELECT_USER_TYPE', payload: storedUserType });
        }
    }, []);

    return (
        <UserTypeContext.Provider value={{ state, selectUserType, clearSelection }}>
            {children}
        </UserTypeContext.Provider>
    );
}

export function useUserType() {
    const context = useContext(UserTypeContext);
    if (context === undefined) {
        throw new Error('useUserType must be used within a UserTypeProvider');
    }
    return context;
}

// Keep these for backward compatibility with existing components
export function useAuth() {
    return useUserType();
}

export function AuthProvider({ children }: { children: ReactNode }) {
    return <UserTypeProvider>{children}</UserTypeProvider>;
}
