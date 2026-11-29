#include "AegisMatchMannerisms.h"
#include <cassert>
#include <iostream>

using namespace AegisMatch;

int main()
{
    Mannerisms Roman, Cody;
    PoseWindow W{Wrestler::Roman, Beat::Control, Stage::Heat, 1, 400, 72, true, false, true, false};
    const Pose* P = Roman.Select(W);
    assert(P && P->Id == Gesture::RomanBeckon && P->Taunt);
    Roman.Started(*P, W);
    assert(!Roman.Select(W));
    ++W.Event;
    W.Tick += 210;
    assert(!Roman.Select(W));
    W.When = Beat::NearFall;
    P = Roman.Select(W);
    assert(P && P->Id == Gesture::RomanCount && !P->Taunt);
    W.CommitOrCoverDue = true;
    assert(!Roman.Select(W));
    W.CommitOrCoverDue = false;
    W.FreeOnGround = false;
    assert(!Roman.Select(W));
    W.FreeOnGround = true;
    W.When = Beat::Signature;
    W.SetupClipHasGesture = true;
    assert(!Roman.Select(W));
    W.SetupClipHasGesture = false;
    assert(Roman.Select(W)->Id == Gesture::RomanFist);

    W.Who = Wrestler::Cody;
    W.When = Beat::Rally;
    assert(!Cody.Select(W));
    W.Phase = Stage::Comeback;
    W.TauntAllowed = false;
    assert(!Cody.Select(W));
    W.TauntAllowed = true;
    assert(Cody.Select(W)->Id == Gesture::CodyRally);
    W.SafeTicks = 60;
    assert(!Cody.Select(W));
    W.When = Beat::BionicElbow;
    assert(Cody.Select(W)->Id == Gesture::CodyDusty);
    W.When = Beat::Victory;
    assert(!Cody.Select(W));
    assert(!Winner(Wrestler::Roman, false));
    assert(Winner(Wrestler::Roman, true)->Id == Gesture::RomanVictory);
    assert(Winner(Wrestler::Cody, true)->Id == Gesture::CodyVictory);

    assert(VarietyWeight({3, 0, 0}, true, false) > VarietyWeight({3, 1, 0}, true, false));
    assert(VarietyWeight({3, 1, 0}, true, false) > VarietyWeight({3, 1, 1}, true, false));
    assert(VarietyWeight({6, 8, 5}, true, true) > 0.0);
    assert(VarietyWeight({3, 0, 0}, false, false) == 0.0);
    assert(VarietyWeight({3, 3, 2}, true, true) < VarietyWeight({3, 3, 2}, true, false));
    std::cout << "Match gesture eligibility, victory and move-variety checks passed.\n";
}
