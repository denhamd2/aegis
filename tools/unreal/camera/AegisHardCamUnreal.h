#pragma once

#include "Camera/CameraTypes.h"
#include "CoreMinimal.h"
#include "Math/RotationMatrix.h"
#include "AegisHardCam.h"

// Construct this from the arena's authored hard-camera side and mat center.
// Project gameplay bounds and authored action markers before resolving a view.
struct FAegisHardCamSpace
{
    FVector MatCenter;
    FVector IntoRing;

    FAegisHardCamSpace(const FVector& InMatCenter, const FVector& InIntoRing)
        : MatCenter(InMatCenter),
          IntoRing(FVector(InIntoRing.X, InIntoRing.Y, 0).GetSafeNormal())
    {
    }

    bool IsValid() const
    {
        return !IntoRing.ContainsNaN() && !IntoRing.IsNearlyZero() && !MatCenter.ContainsNaN();
    }

    FVector Right() const
    {
        return FVector::CrossProduct(FVector::UpVector, IntoRing);
    }

    AegisHardCam::Point Project(const FVector& WorldPoint) const
    {
        const FVector Offset = WorldPoint - MatCenter;
        return {FVector::DotProduct(Offset, Right()), FVector::DotProduct(Offset, IntoRing), Offset.Z};
    }

    static double EffectiveAspect(double ViewportAspectRatio, const FMinimalViewInfo& View)
    {
        return View.bConstrainAspectRatio ? View.AspectRatio : ViewportAspectRatio;
    }

    bool Apply(const AegisHardCam::View& Shot, double ViewportAspectRatio, FMinimalViewInfo& View) const
    {
        if (!IsValid() || !Shot.HasCoverage || !FMath::IsFinite(ViewportAspectRatio) || ViewportAspectRatio <= 0.0)
            return false;

        // Use the constrained rectangle if the existing camera letterboxes.
        const double Aspect = EffectiveAspect(ViewportAspectRatio, View);
        if (!FMath::IsFinite(Aspect) || Aspect <= 0.0)
            return false;

        const double Pitch = AegisHardCam::Radians(Shot.PitchDown);
        View.Location = MatCenter + Right() * Shot.Lateral - IntoRing * Shot.Distance +
            FVector::UpVector * Shot.Height;
        const FVector Direction = IntoRing * std::cos(Pitch) - FVector::UpVector * std::sin(Pitch);
        View.Rotation = FRotationMatrix::MakeFromXZ(Direction, FVector::UpVector).Rotator();
        View.FOV = static_cast<float>(AegisHardCam::HorizontalFov(Shot.VerticalFov, Aspect));
        View.AspectRatioAxisConstraint = AspectRatio_MaintainXFOV;
        return true;
    }
};
