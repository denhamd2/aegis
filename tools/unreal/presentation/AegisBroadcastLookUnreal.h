#pragma once

#include "Camera/CameraTypes.h"
#include "Camera/PlayerCameraManager.h"
#include "CineCameraComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/LightComponent.h"
#include "Components/PrimitiveComponent.h"
#include "Components/SceneComponent.h"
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

// Bind the existing light, fixture head and optional tapered shaft to one
// +X-facing pivot. Supply one dynamic material per shaft so each can fade.
struct BeamBinding
{
    TWeakObjectPtr<USceneComponent> Pivot;
    TWeakObjectPtr<ULightComponent> Lamp;
    TWeakObjectPtr<UPrimitiveComponent> Shaft;
    TWeakObjectPtr<UMaterialInstanceDynamic> ShaftMaterial;
    FRotator RestAim = FRotator::ZeroRotator;
    LightChannel Channel = LightChannel::StageUpBeam;
    float AuthoredIntensity = 0.0f;
    float AuthoredShaft = 0.0f;
    double PhaseOffsetCycles = 0.0;

    // FollowPoint is only used for the ramp follow spot. Pass the stable
    // wrestler mark used by the existing entrance director.
    void Apply(const LightLevels& Levels, BeamClock Clock, const FVector& CameraLocation,
               const FVector* FollowPoint = nullptr)
    {
        USceneComponent* Head = Pivot.Get();
        if (!Head)
            return;
        const BeamFrame Frame = SampleBeam(Levels, Channel, Clock, PhaseOffsetCycles);
        const bool bFollow = Channel == LightChannel::RampFollow;
        FVector FollowDirection = FVector::ZeroVector;
        if (bFollow && FollowPoint && !FollowPoint->ContainsNaN())
            FollowDirection = (*FollowPoint - Head->GetComponentLocation()).GetSafeNormal();
        const bool bTracking = bFollow && Frame.Level > 0.0 && !FollowDirection.IsNearlyZero();
        const FQuat Pan(FVector::UpVector, FMath::DegreesToRadians(Frame.PanDegrees));
        const FQuat Tilt = FRotator(Frame.TiltDegrees, 0.0, 0.0).Quaternion();
        const FRotator Aim = (Pan * RestAim.Quaternion() * Tilt).Rotator();
        if (bTracking)
        {
            const FRotator TrackingAim = FollowDirection.Rotation();
            if (!Head->GetComponentRotation().Equals(TrackingAim, 0.01))
                Head->SetWorldRotation(TrackingAim);
        }
        else if (!Head->GetRelativeRotation().Equals(Aim, 0.01))
        {
            Head->SetRelativeRotation(Aim);
        }

        const float Level = !bFollow || bTracking ? static_cast<float>(Frame.Level) : 0.0f;
        if (auto* Light = Lamp.Get())
        {
            const float Intensity = AuthoredIntensity * Level;
            if (!FMath::IsNearlyEqual(Intensity, LastLamp))
            {
                Light->SetIntensity(Intensity);
                LastLamp = Intensity;
            }
        }
        if (auto* Mesh = Shaft.Get())
        {
            auto* Material = ShaftMaterial.Get();
            const FVector ToCamera = CameraLocation.ContainsNaN() ? FVector::ZeroVector :
                (CameraLocation - Head->GetComponentLocation()).GetSafeNormal();
            const double Dot = ToCamera.IsNearlyZero() ? 1.0 :
                FVector::DotProduct(Head->GetForwardVector(), ToCamera);
            const float Strength = AuthoredShaft * Level * static_cast<float>(BeamShaftVisibility(Dot));
            const bool bVisible = Material && Strength > 0.001f;
            if (Mesh->IsVisible() != bVisible)
                Mesh->SetVisibility(bVisible);
            if (bVisible && !FMath::IsNearlyEqual(Strength, LastShaft))
            {
                static const FName BeamIntensity(TEXT("BeamIntensity"));
                Material->SetScalarParameterValue(BeamIntensity, Strength);
                LastShaft = Strength;
            }
        }
    }

private:
    float LastLamp = -1.0f;
    float LastShaft = -1.0f;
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
