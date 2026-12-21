// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

interface IGuardianRegistry {
    function isGuardian(address account) external view returns (bool);
}

contract Bridge {
    IGuardianRegistry public registry;
    bool public paused;

    constructor(IGuardianRegistry registry_) {
        registry = registry_;
        paused = true;
    }

    function unpause(IGuardianRegistry source) external {
        require(source == registry && source.isGuardian(msg.sender));
        paused = false;
    }
}
