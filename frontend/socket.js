// socket.js — Socket.IO client for the CodeSync editor
// Handles all real-time events: code sync, cursors, chat, presence.

const CS = {
  socket:      null,
  username:    null,
  roomId:      null,
  activeFile:  null,
  files:       {},
  syncTimer:   null,
  remoteCursors: {},  // username → { line, col, color }

  // --- Connect & join -------------------------------------------------------

  connect(serverUrl, username, roomId) {
    this.username = username;
    this.roomId   = roomId;

    this.socket = io(serverUrl, { transports: ['websocket'] });

    this.socket.on('connect', () => {
      this.socket.emit('join_room', { token: sessionStorage.getItem('cs_token'), room_id: roomId, username });
    });

    this.socket.on('disconnect', () => {
      CS.onStatusChange?.('disconnected');
    });

    this.socket.on('room_state',   (d) => CS._onRoomState(d));
    this.socket.on('code_update',  (d) => CS._onCodeUpdate(d));
    this.socket.on('cursor_update',(d) => CS._onCursorUpdate(d));
    this.socket.on('chat_message', (d) => CS._onChatMessage(d));
    this.socket.on('user_joined',  (d) => CS._onUserJoined(d));
    this.socket.on('user_left',    (d) => CS._onUserLeft(d));
    this.socket.on('file_created', (d) => CS._onFileCreated(d));
    this.socket.on('file_switched',(d) => CS._onFileSwitched(d));
    this.socket.on('error',        (d) => CS.onError?.(d.message));
  },

  disconnect() {
    if (this.socket) {
      this.socket.emit('leave_room', {});
      this.socket.disconnect();
      this.socket = null;
    }
  },

  // --- Outgoing events ------------------------------------------------------

  sendCodeChange(filename, content) {
    // Debounce — we don't want to spam the server on every keystroke
    clearTimeout(this.syncTimer);
    this.syncTimer = setTimeout(() => {
      this.socket?.emit('code_change', { filename, content });
    }, 60);
  },

  sendCursorMove(filename, line, col) {
    this.socket?.emit('cursor_move', { filename, line, col });
  },

  sendChat(text) {
    this.socket?.emit('chat_message', { text });
  },

  createFile(filename) {
    this.socket?.emit('create_file', { filename });
  },

  switchFile(filename) {
    this.socket?.emit('switch_file', { filename });
  },

  // --- Incoming handlers (override these in index.html) ---------------------

  _onRoomState(data) {
    this.files      = data.files;
    this.activeFile = data.active_file;
    CS.onRoomState?.(data);
  },

  _onCodeUpdate(data) {
    if (this.files) this.files[data.filename] = data.content;
    CS.onCodeUpdate?.(data);
  },

  _onCursorUpdate(data) {
    if (data.username === this.username) return;
    this.remoteCursors[data.username] = {
      line: data.line, col: data.col,
      color: data.color, filename: data.filename,
    };
    CS.onCursorUpdate?.(data);
  },

  _onChatMessage(data) {
    CS.onChatMessage?.(data);
  },

  _onUserJoined(data) {
    CS.onUserJoined?.(data);
  },

  _onUserLeft(data) {
    delete this.remoteCursors[data.username];
    CS.onUserLeft?.(data);
  },

  _onFileCreated(data) {
    if (this.files) this.files[data.filename] = '';
    CS.onFileCreated?.(data);
  },

  _onFileSwitched(data) {
    this.activeFile = data.filename;
    if (this.files) this.files[data.filename] = data.content;
    this.remoteCursors = {};  // clear stale cursors on file switch
    CS.onFileSwitched?.(data);
  },
};