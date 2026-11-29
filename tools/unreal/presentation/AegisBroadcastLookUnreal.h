#pragma once

#include "Camera/CameraTypes.h"
#include "Camera/PlayerCameraManager.h"
#include "CineCameraComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/LightComponent.h"
#include "Engine/Scene.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Math/RotationMatrix.h"
#include "AegisBroadcastLook.h"

namespace AegisBroadcast
{
// Call on the director's existing CineCamera. No change to filmback or
// focal length. The action director and master keep control of framing.
inline void ApplyLens(const Optics& Frame, UCineCameraComponent& Camera)
{
    FCameraFocusSettings Focus = Camera.FocusSettings;
    Focus.FocusMethod = Frame.FocusDistance > 0.0 ? ECameraFocusMethod::Manual : ECameraFocusMethod::Disable;
    Focus.bSmoothFocusChanges = false; // The shot clock owns the focus pull.
    if (Frame.FocusDistance > 0.0)
    {
        Focus.ManualFocusDistance = static_cast<float>(Frame.FocusDistance);
        Camera.SetCurrentAperture(static_cast<float>(Frame.FStop));
    }
    Camera.SetFocusSettings(Focus);
}

// Use a fresh, un-offset view from the existing director each frame.
inline void ApplyView(const Optics& Frame, FMinimalViewInfo& View, APlayerCameraManager* Manager)
{
    const auto Basis = FRotationMatrix(View.Rotation);
    View.Location += Basis.GetUnitAxis(EAxis::Y) * Frame.RightOffset +
        Basis.GetUnitAxis(EAxis::Z) * Frame.HeightOffset;
    View.Rotation.Yaw += Frame.YawOffset;
    View.Rotation.Pitch += Frame.PitchOffset;

    if (Frame.ResetCameraHistory && Manager)
        Manager->SetGameCameraCutThisFrame();
}

// Pass the calibrated arena value after evaluating the camera. Keep the
// f-stop from affecting arena exposure when the director changes lenses.
inline void ApplyPostProcess(const Optics& Frame, float ExposureBias, FPostProcessSettings& Settings)
{
    Settings.bOverride_MotionBlurAmount = true;
    Settings.MotionBlurAmount = static_cast<float>(Frame.MotionBlur);
    Settings.bOverride_AutoExposureMethod = true;
    Settings.AutoExposureMethod = AEM_Manual;
    Settings.bOverride_AutoExposureApplyPhysicalCameraExposure = true;
    Settings.AutoExposureApplyPhysicalCameraExposure = false;
    Settings.bOverride_AutoExposureBias = true;
    Settings.AutoExposureBias = ExposureBias;
}

// Apply authored absolute baselines through the existing fixture and material
// bindings. Create bindings when the arena loads or its materials change.
struct LightBinding
{
    TWeakObjectPtr<ULightComponent> Component;
    LightChannel Channel = LightChannel::RingKey;
    float AuthoredIntensity = 0.0f;
    float LastApplied = -1.0f;

    void Apply(const LightLevels& Levels)
    {
        auto* Light = Component.Get();
        if (!Light)
            return;
        const float Intensity = AuthoredIntensity * static_cast<float>(Levels[ChannelIndex(Channel)]);
        if (!FMath::IsNearlyEqual(Intensity, LastApplied))
        {
            Light->SetIntensity(Intensity);
            LastApplied = Intensity;
        }
    }
};

struct CrowdBinding
{
    TWeakObjectPtr<UMaterialInstanceDynamic> Material;
    LightChannel Channel = LightChannel::CrowdFront;
    FName EmissionParameter;
    float AuthoredEmission = 0.0f;
    float LastApplied = -1.0f;

    void Apply(const LightLevels& Levels)
    {
        auto* Instance = Material.Get();
        if (!Instance || EmissionParameter.IsNone())
            return;
        const float Emission = AuthoredEmission * static_cast<float>(Levels[ChannelIndex(Channel)]);
        if (!FMath::IsNearlyEqual(Emission, LastApplied))
        {
            Instance->SetScalarParameterValue(EmissionParameter, Emission);
            LastApplied = Emission;
        }
    }
};

struct ArenaHazeBinding
{
    TWeakObjectPtr<UExponentialHeightFogComponent> Component;
    float AuthoredDensity = 0.0f;
    float LastApplied = -1.0f;

    void Apply(const LightLevels& Levels)
    {
        auto* Haze = Component.Get();
        if (!Haze)
            return;
        const float Density = AuthoredDensity * static_cast<float>(Levels[ChannelIndex(LightChannel::ArenaHaze)]);
        if (!FMath::IsNearlyEqual(Density, LastApplied))
        {
            Haze->SetFogDensity(Density);
            LastApplied = Density;
        }
    }
};
}
