const AUTH_KEYS = {
  USERS: "cs_users",
  SESSION: "cs_session"
};

function loadAuthJSON(key, fallback) {
  try {
    const raw = localStorage.getItem(key);
    return raw ? JSON.parse(raw) : fallback;
  } catch (e) {
    return fallback;
  }
}

function getUsers() {
  let users = loadAuthJSON(AUTH_KEYS.USERS, null);
  if (!Array.isArray(users) || !users.length) {
    users = [
      { username: "admin", password: "admin123", name: "Administrator", role: "admin", approved: true },
      { username: "teacher1", password: "123", name: "Prof. Wang", role: "teacher", approved: true }
    ];
    localStorage.setItem(AUTH_KEYS.USERS, JSON.stringify(users));
  }
  return users.map(u => ({ approved: true, ...u }));
}

function saveUsers(users) {
  localStorage.setItem(AUTH_KEYS.USERS, JSON.stringify(users));
}

function getCurrentUser() {
  const username = loadAuthJSON(AUTH_KEYS.SESSION, null);
  if (!username) return null;
  const user = getUsers().find(u => u.username === username);
  if (!user || user.approved === false) return null;
  return user;
}

function isAdminUser() {
  const u = getCurrentUser();
  return Boolean(u && u.role === "admin");
}

function requireAuth(targetPage = "roomsearch_1.html") {
  const user = getCurrentUser();
  if (!user) {
    location.replace(`login.html?redirect=${encodeURIComponent(targetPage)}`);
    return null;
  }
  return user;
}

function loginUser(username, password) {
  const u = getUsers().find(x => x.username === username.trim() && x.password === password);
  if (!u) return { ok: false, msg: "Wrong username or password." };
  if (u.approved === false) return { ok: false, msg: "Account pending admin approval (帳號審核中)." };
  localStorage.setItem(AUTH_KEYS.SESSION, JSON.stringify(u.username));
  return { ok: true, user: u };
}

function registerUser({ name, username, password, role = "student" }) {
  const cleanUser = username.trim();
  if (!name.trim() || !cleanUser || !password) {
    return { ok: false, msg: "Please fill in all fields." };
  }
  const users = getUsers();
  if (users.some(u => u.username === cleanUser)) {
    return { ok: false, msg: "Username already exists." };
  }
  users.push({
    name: name.trim(),
    username: cleanUser,
    password,
    role,
    approved: false
  });
  saveUsers(users);
  return { ok: true, msg: "Registered! Waiting for admin approval (註冊成功，等待管理員審核)." };
}

function approveUser(username, approved = true) {
  const users = getUsers();
  const target = users.find(u => u.username === username);
  if (!target) return;
  target.approved = approved;
  saveUsers(users);
}

function deleteUserAccount(username) {
  if (username === "admin") return;
  saveUsers(getUsers().filter(u => u.username !== username));
}

function logoutUser(redirectTo = "login.html") {
  localStorage.removeItem(AUTH_KEYS.SESSION);
  if (redirectTo) location.replace(redirectTo);
}