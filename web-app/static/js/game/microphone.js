let audioContext;
let microphone;
let volumeInterval;
let volumeLevel = 0;
let microphoneSensitivity = 50;
let inputMethod = "voice";
let currentVoiceState = "idle";

const micButton = document.getElementById("mic-button");
const volumeDisplay = document.getElementById("volume");

const sensitivitySlider = document.getElementById("sensitivity-slider");
const sensitivityDisplay = document.getElementById("sensitivity-value");

const inputMethodSelect = document.getElementById("input-method");
const controlInstructions = document.getElementById("control-instructions");

function applyInputMethod(method) {
    inputMethod = method;
    inputMethodSelect.value = method;

    const keyboardMode = method === "keyboard";

    sensitivitySlider.disabled = keyboardMode;

    controlInstructions.textContent = keyboardMode
        ? "Right Arrow to move | Spacebar to jump"
        : "Speak to walk and speak louder to jump!";
}

function applyMicrophoneSensitivity(sensitivity) {
    microphoneSensitivity = sensitivity;
    sensitivitySlider.value = sensitivity;
    sensitivityDisplay.textContent = sensitivity;

    updateVoiceState();
}

inputMethodSelect.addEventListener("change", () => {
    applyInputMethod(inputMethodSelect.value);
    inputMethodSelect.blur();
});

sensitivitySlider.addEventListener("input", () => {
    applyMicrophoneSensitivity(Number(sensitivitySlider.value));
});

function getVoiceThresholds() {
    const factor = 1.75 - microphoneSensitivity * 0.015;

    return {
        walk: 10 * factor,
        jump: 35 * factor
    };
}

function updateVoiceState() {
    const thresholds = getVoiceThresholds();

    const jumpThreshold = currentVoiceState === "jump"
        ? thresholds.jump * 0.8
        : thresholds.jump;

    const walkThreshold = currentVoiceState !== "idle"
        ? thresholds.walk * 0.8
        : thresholds.walk;

    if (volumeLevel >= jumpThreshold) {
        currentVoiceState = "jump";
    } else if (volumeLevel >= walkThreshold) {
        currentVoiceState = "walk";
    } else {
        currentVoiceState = "idle";
    }
}

function getVoiceState() {
    return currentVoiceState;
}

async function startMicrophone() {
    microphone = await navigator.mediaDevices.getUserMedia({
        audio: true
    });

    audioContext = new AudioContext();
    await audioContext.resume();

    const source = audioContext.createMediaStreamSource(microphone);
    const analyser = audioContext.createAnalyser();

    source.connect(analyser);

    const samples = new Float32Array(analyser.fftSize);

    volumeInterval = setInterval(() => {
        analyser.getFloatTimeDomainData(samples);

        let sum = 0;

        for (let sample of samples) {
            sum += sample * sample;
        }

        const rawVolume = Math.sqrt(sum / samples.length) * 100;

        const filteredVolume = rawVolume < 1 ? 0 : rawVolume;

        const smoothingFactor = filteredVolume > volumeLevel
            ? 0.65
            : 0.35;

        volumeLevel += (filteredVolume - volumeLevel) * smoothingFactor;

        if (volumeLevel < 0.1) {
            volumeLevel = 0;
        }

        updateVoiceState();

        volumeDisplay.textContent = volumeLevel.toFixed(1);
    }, 50);
}

async function stopMicrophone() {
    clearInterval(volumeInterval);

    if (microphone) {
        microphone.getTracks().forEach(track => track.stop());
        microphone = null;
    }

    if (audioContext) {
        await audioContext.close();
        audioContext = null;
    }

    volumeLevel = 0;
    currentVoiceState = "idle";
    volumeDisplay.textContent = "0";
}

micButton.addEventListener("click", async () => {
    micButton.disabled = true;

    try {
        if (microphone) {
            await stopMicrophone();
            micButton.textContent = "Enable Microphone";
        } else {
            await startMicrophone();
            micButton.textContent = "Disable Microphone";
        }
    } catch (error) {
        await stopMicrophone();
        micButton.textContent = "Enable Microphone";
        alert("Microphone error: " + error.message);
    } finally {
        micButton.disabled = false;
    }
});

async function loadPlayerPreferences() {
    inputMethodSelect.disabled = true;
    sensitivitySlider.disabled = true;

    try {
        const response = await fetch("/api/preferences", {
            cache: "no-store"
        });

        if (response.status === 401) {
            return;
        }

        if (!response.ok) {
            throw new Error("Unable to retrieve player preferences.");
        }

        const settings = await response.json();

        if (
            !["voice", "keyboard"].includes(
                settings.preferred_input_method
            ) ||
            !Number.isInteger(settings.microphone_sensitivity) ||
            settings.microphone_sensitivity < 0 ||
            settings.microphone_sensitivity > 100
        ) {
            throw new Error("Invalid player preferences.");
        }

        applyInputMethod(settings.preferred_input_method);
        applyMicrophoneSensitivity(
            settings.microphone_sensitivity
        );
    } catch (error) {
        console.warn("Could not load preferences:", error.message);
    } finally {
        inputMethodSelect.disabled = false;
        sensitivitySlider.disabled = inputMethod === "keyboard";
    }
}

loadPlayerPreferences();