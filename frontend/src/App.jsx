
import { useState, useEffect } from 'react'

import {
  registerUser,
  loginUser,
  getCurrentUser
} from './services/api'

import './App.css'
import ChatDashboard from './components/ChatDashboard'


function App() {

  // -----------------------------------
  // LOGIN / REGISTRATION STATE
  // -----------------------------------

  const [isLogin, setIsLogin] = useState(true)

  const [username, setUsername] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')


  // -----------------------------------
  // API STATES
  // -----------------------------------

  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')


  // -----------------------------------
  // AUTHENTICATION STATES
  // -----------------------------------

  const [user, setUser] = useState(null)
  const [checkingAuth, setCheckingAuth] = useState(true)


  // -----------------------------------
  // NORMALIZE USER INFORMATION
  // -----------------------------------

  function normalizeUser(userData) {

    const userEmail = userData.email || ''

    return {
      ...userData,

      id: userData.id || userData.user_id,

      username:
        userData.username ||
        userEmail.split('@')[0] ||
        'User',

      email: userEmail
    }
  }


  // -----------------------------------
  // RESTORE LOGIN AFTER PAGE REFRESH
  // -----------------------------------

  useEffect(() => {

    async function restoreLogin() {

      const token = sessionStorage.getItem('access_token')

      if (!token) {

        setCheckingAuth(false)
        return

      }

      try {

        // Verify saved JWT with Auth Service
        const userData = await getCurrentUser(token)

        // Restore complete user information
        const restoredUser = normalizeUser(userData)

        setUser(restoredUser)

        console.log('Login session restored successfully')

      } catch (err) {

        console.error('Session restoration failed:', err)

        // Remove invalid or expired token
        sessionStorage.removeItem('access_token')

        setUser(null)

      } finally {

        setCheckingAuth(false)

      }

    }

    restoreLogin()

  }, [])


  // -----------------------------------
  // HANDLE LOGIN AND REGISTRATION
  // -----------------------------------

  async function handleSubmit(event) {

    event.preventDefault()

    setError('')
    setSuccess('')
    setLoading(true)

    try {

      if (isLogin) {

        // Call Auth Service login API
        const data = await loginUser(email, password)

        // Save JWT token
        sessionStorage.setItem(
          'access_token',
          data.access_token
        )

        // Normalize user information
        const loggedInUser = normalizeUser(data.user)

        setUser(loggedInUser)

        setSuccess('Login successful!')

      } else {

        // Call Auth Service registration API
        const data = await registerUser(
          username,
          email,
          password
        )

        setSuccess(data.message)

        // Switch to login after registration
        setIsLogin(true)

        setUsername('')
        setPassword('')

      }

    } catch (err) {

      setError(err.message)

    } finally {

      setLoading(false)

    }

  }


  // -----------------------------------
  // SWITCH LOGIN / REGISTRATION MODE
  // -----------------------------------

  function switchMode(mode) {

    setIsLogin(mode)

    setUsername('')
    setPassword('')

    setError('')
    setSuccess('')

  }


  // -----------------------------------
  // LOGOUT
  // -----------------------------------

  function handleLogout() {

    // Remove saved JWT
    sessionStorage.removeItem('access_token')

    // Clear user information
    setUser(null)

    setUsername('')
    setEmail('')
    setPassword('')

    setError('')
    setSuccess('')

    setIsLogin(true)

  }


  // -----------------------------------
  // RESTORING SESSION SCREEN
  // -----------------------------------

  if (checkingAuth) {

    return (

      <div className="auth-page">

        <div className="auth-card">

          <div className="brand">

            <div className="brand-icon">✦</div>

            <span>Local RAG Assistant</span>

          </div>

          <div className="auth-heading">

            <h1>Restoring your session...</h1>

            <p>Please wait while we verify your login.</p>

          </div>

        </div>

      </div>

    )

  }


  // -----------------------------------
  // AUTHENTICATED DASHBOARD
  // -----------------------------------

  if (user) {

    return (

      <ChatDashboard
        user={user}
        onLogout={handleLogout}
      />

    )

  }


  // -----------------------------------
  // LOGIN / REGISTRATION PAGE
  // -----------------------------------

  return (

    <div className="auth-page">

      <div className="auth-card">

        <div className="brand">

          <div className="brand-icon">✦</div>

          <span>Local RAG Assistant</span>

        </div>


        <div className="auth-heading">

          <h1>

            {isLogin
              ? 'Welcome back'
              : 'Create your account'}

          </h1>

          <p>

            {isLogin
              ? 'Sign in to continue learning with your documents.'
              : 'Create an account to start chatting with your documents.'}

          </p>

        </div>


        {/* LOGIN / REGISTER TABS */}

        <div className="auth-tabs">

          <button
            type="button"
            className={isLogin ? 'active' : ''}
            onClick={() => switchMode(true)}
          >

            Sign in

          </button>


          <button
            type="button"
            className={!isLogin ? 'active' : ''}
            onClick={() => switchMode(false)}
          >

            Create account

          </button>

        </div>


        {/* AUTHENTICATION FORM */}

        <form onSubmit={handleSubmit}>

          {!isLogin && (

            <div className="form-group">

              <label htmlFor="username">
                Username
              </label>

              <input
                id="username"
                type="text"
                placeholder="Enter your username"
                value={username}
                onChange={(event) =>
                  setUsername(event.target.value)
                }
                minLength={3}
                maxLength={100}
                required
              />

            </div>

          )}


          <div className="form-group">

            <label htmlFor="email">
              Email address
            </label>

            <input
              id="email"
              type="email"
              placeholder="Enter your email"
              value={email}
              onChange={(event) =>
                setEmail(event.target.value)
              }
              required
            />

          </div>


          <div className="form-group">

            <label htmlFor="password">
              Password
            </label>

            <input
              id="password"
              type="password"
              placeholder="Enter your password"
              value={password}
              onChange={(event) =>
                setPassword(event.target.value)
              }
              minLength={isLogin ? undefined : 8}
              required
            />

          </div>


          {/* ERROR MESSAGE */}

          {error && (

            <div className="error-message">

              {error}

            </div>

          )}


          {/* SUCCESS MESSAGE */}

          {success && (

            <div className="success-message">

              {success}

            </div>

          )}


          {/* SUBMIT BUTTON */}

          <button
            type="submit"
            className="submit-button"
            disabled={loading}
          >

            {loading
              ? 'Please wait...'
              : isLogin
                ? 'Sign in'
                : 'Create account'}

          </button>

        </form>


        {/* SWITCH AUTHENTICATION MODE */}

        <div className="auth-footer">

          {isLogin
            ? "Don't have an account?"
            : 'Already have an account?'}


          <button
            type="button"
            onClick={() => switchMode(!isLogin)}
          >

            {isLogin
              ? 'Create account'
              : 'Sign in'}

          </button>

        </div>


        <div className="bottom-text">

          Your documents. Your knowledge. Your AI assistant.

        </div>

      </div>

    </div>

  )

}


export default App
